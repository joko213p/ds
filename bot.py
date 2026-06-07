import os
import logging
import re
import tempfile
import asyncio
from pathlib import Path

from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
import yt_dlp

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN")

TIKTOK_PROFILE_PATTERN = re.compile(
    r"https?://(www\.)?tiktok\.com/@[\w._-]+/?$"
)

MAX_FILE_SIZE = 49 * 1024 * 1024  # 49 Mo (limite Telegram)


# ---------------------------------------------------------------------------
# Commandes
# ---------------------------------------------------------------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Salut ! Je suis ton bot TikTok Downloader.\n\n"
        "Envoie-moi le lien d'un profil TikTok public, par exemple :\n"
        "https://www.tiktok.com/@nomducompte\n\n"
        "Je téléchargerai toutes les vidéos et photos du compte ! 🎬📸"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 Comment utiliser ce bot :\n\n"
        "1. Copie le lien d'un profil TikTok public\n"
        "   ex : https://www.tiktok.com/@nomducompte\n"
        "2. Colle-le ici et envoie\n"
        "3. Le bot télécharge toutes les vidéos et photos\n\n"
        "⚠️ Notes :\n"
        "- Comptes publics uniquement\n"
        "- Fichiers > 50 Mo ignorés automatiquement\n"
        "- Les posts photos arrivent image par image avec numérotation"
    )


# ---------------------------------------------------------------------------
# Helpers yt-dlp (exécutés dans un thread pour ne pas bloquer le bot)
# ---------------------------------------------------------------------------

def _build_ydl_opts(output_dir: str, filename_stem: str) -> dict:
    """Options yt-dlp pour un téléchargement dans output_dir."""
    return {
        "outtmpl": os.path.join(output_dir, f"{filename_stem}.%(ext)s"),
        "quiet": True,
        "no_warnings": True,
        "writeinfojson": False,
        "skip_download": False,
        "format": "best",
        "extract_flat": False,
    }


def _extract_entries(url: str) -> list:
    """
    Extrait uniquement les métadonnées du profil (sans télécharger).
    Retourne une liste de dicts, un par post.
    """
    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": False,
        "writeinfojson": False,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)

    if info is None:
        return []
    if "entries" in info:
        # Filtre les entrées None éventuelles
        return [e for e in info["entries"] if e is not None]
    return [info]


def _get_photo_urls(entry: dict) -> list:
    """
    Détecte si l'entrée est un post photo (diaporama TikTok) et retourne
    la liste des URLs des images, ou une liste vide si c'est une vidéo.

    yt-dlp expose les photos de deux façons selon la version :
      - entry["images"]          → liste de dicts {url, ...}
      - entry["requested_formats"] avec vtype image
    On essaie les deux, plus un fallback sur les thumbnails si besoin.
    """
    # Méthode 1 : champ "images" direct (yt-dlp >= 2024.x)
    raw_images = entry.get("images")
    if raw_images and isinstance(raw_images, list):
        urls = []
        for img in raw_images:
            if isinstance(img, dict):
                u = img.get("url") or img.get("thumbnail")
            else:
                u = str(img)
            if u:
                urls.append(u)
        if urls:
            return urls

    # Méthode 2 : formats de type image
    formats = entry.get("formats") or []
    image_urls = [
        f["url"] for f in formats
        if isinstance(f, dict) and f.get("vcodec") == "none" and f.get("acodec") == "none"
        and f.get("url", "").startswith("http")
    ]
    if image_urls:
        return image_urls

    return []


def _download_video(entry: dict, tmpdir: str) -> str | None:
    """
    Télécharge la vidéo d'une entrée dans tmpdir.
    Retourne le chemin absolu du fichier, ou None en cas d'échec.
    """
    post_url = entry.get("webpage_url") or entry.get("url")
    if not post_url:
        return None

    # Nom de fichier déterministe basé sur l'ID du post
    safe_id = re.sub(r"[^\w\-]", "_", str(entry.get("id", "video")))
    opts = _build_ydl_opts(tmpdir, safe_id)

    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([post_url])

    # Retrouve le fichier téléchargé (extension inconnue à l'avance)
    for f in Path(tmpdir).iterdir():
        if f.stem == safe_id and f.suffix.lower() not in (".json", ".part", ".ytdl"):
            return str(f)
    return None


# ---------------------------------------------------------------------------
# Handler principal
# ---------------------------------------------------------------------------

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()

    if not TIKTOK_PROFILE_PATTERN.match(text):
        await update.message.reply_text(
            "❌ Ce lien ne semble pas être un profil TikTok valide.\n"
            "Format attendu : https://www.tiktok.com/@nomducompte"
        )
        return

    username = text.rstrip("/").split("/@")[-1]
    await update.message.reply_text(
        f"⏳ Récupération des posts de @{username}...\nPatiente quelques instants 🙏"
    )

    # asyncio.get_running_loop() est la méthode correcte en Python 3.10+
    loop = asyncio.get_running_loop()

    try:
        entries = await loop.run_in_executor(None, lambda: _extract_entries(text))
    except Exception as e:
        logger.error(f"Erreur extraction profil @{username} : {e}")
        await update.message.reply_text(
            "❌ Impossible de récupérer ce profil.\n"
            "Vérifie que le compte est public et que le lien est correct."
        )
        return

    if not entries:
        await update.message.reply_text("😕 Aucun post trouvé sur ce profil.")
        return

    total = len(entries)
    await update.message.reply_text(f"✅ {total} post(s) trouvé(s) ! Envoi en cours... 📤")

    sent = 0
    skipped = 0

    with tempfile.TemporaryDirectory() as tmpdir:
        for idx, entry in enumerate(entries, start=1):
            caption_prefix = f"ssx {idx}/{total}"

            # ── CAS 1 : post photo (diaporama) ──────────────────────────────
            photo_urls = _get_photo_urls(entry)

            if photo_urls:
                photo_total = len(photo_urls)
                post_ok = True
                for photo_idx, img_url in enumerate(photo_urls, start=1):
                    photo_caption = f"{caption_prefix} 📸 photo {photo_idx}/{photo_total}"
                    try:
                        await context.bot.send_photo(
                            chat_id=update.effective_chat.id,
                            photo=img_url,
                            caption=photo_caption
                        )
                        await asyncio.sleep(0.4)  # anti-flood Telegram
                    except Exception as e:
                        logger.warning(f"Erreur envoi photo {photo_idx}/{photo_total} (post {idx}) : {e}")
                        post_ok = False

                if post_ok:
                    sent += 1
                else:
                    skipped += 1
                continue  # passe au post suivant

            # ── CAS 2 : post vidéo ──────────────────────────────────────────
            try:
                filepath = await loop.run_in_executor(
                    None, lambda e=entry: _download_video(e, tmpdir)
                )
            except Exception as e:
                logger.warning(f"Erreur téléchargement vidéo (post {idx}) : {e}")
                skipped += 1
                continue

            if filepath is None:
                logger.warning(f"Fichier introuvable après téléchargement (post {idx})")
                skipped += 1
                continue

            file_size = os.path.getsize(filepath)
            if file_size > MAX_FILE_SIZE:
                await update.message.reply_text(
                    f"⚠️ {caption_prefix} — vidéo trop lourde "
                    f"({file_size // (1024 * 1024)} Mo), ignorée."
                )
                skipped += 1
                os.remove(filepath)
                continue

            try:
                with open(filepath, "rb") as f:
                    await context.bot.send_video(
                        chat_id=update.effective_chat.id,
                        video=f,
                        caption=caption_prefix,
                        supports_streaming=True
                    )
                sent += 1
            except Exception as e:
                logger.warning(f"Erreur envoi vidéo (post {idx}) : {e}")
                skipped += 1
            finally:
                if os.path.exists(filepath):
                    os.remove(filepath)

            await asyncio.sleep(1)  # anti-flood Telegram entre deux vidéos

    # ── Résumé final ────────────────────────────────────────────────────────
    summary = f"🎉 Terminé pour @{username} !\n✅ Envoyé : {sent}/{total}"
    if skipped:
        summary += f"\n⚠️ Ignoré(s) : {skipped} (trop lourd ou erreur)"
    await update.message.reply_text(summary)


# ---------------------------------------------------------------------------
# Point d'entrée
# ---------------------------------------------------------------------------

def main():
    if not BOT_TOKEN:
        raise ValueError(
            "❌ BOT_TOKEN manquant ! Ajoute-le dans les variables d'environnement Railway."
        )

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("🤖 Bot démarré et en écoute !")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
