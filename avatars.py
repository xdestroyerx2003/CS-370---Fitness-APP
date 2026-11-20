"""Profile picture drawing and picture-file import."""

from pathlib import Path
import shutil
import time
import tkinter as tk
from social_models import AVATAR_COLORS
from ui_theme import BORDER

MAX_PICTURE_BYTES = 5 * 1024 * 1024


class AvatarView(tk.Canvas):
    """A square profile picture: an uploaded image (centered and cropped) or initials on a color."""

    def __init__(self, parent, service, size=56):
        super().__init__(parent, width=size, height=size, bg=parent.cget("bg"),
                         highlightthickness=1, highlightbackground=BORDER, bd=0)
        self.service, self.size, self._photo = service, size, None

    def show(self, profile, color=None, picture=None):
        """Draw `profile`; `color` / `picture` preview unsaved choices (picture=False hides the upload)."""
        self.delete("all")
        self._photo = None
        size = self.size
        color = profile.avatar_color if color is None else color
        path = self.service.avatar_path(profile) if picture is None else (picture or None)
        if path:
            try:
                photo = tk.PhotoImage(file=str(path))
                side = min(photo.width(), photo.height())
                if side >= size:
                    photo = photo.subsample(side // size)
                else:
                    photo = photo.zoom(-(-size // side))
                self._photo = photo  # keep a reference or Tk drops the picture
                self.create_image(size // 2, size // 2, image=photo)
                return
            except tk.TclError:
                pass  # unreadable file: fall back to the colored picture
        background, text = AVATAR_COLORS[color % len(AVATAR_COLORS)]
        self.create_rectangle(0, 0, size, size, fill=background, outline="")
        self.create_text(size // 2, size // 2, text=profile.initials, fill=text,
                         font=("Arial", max(9, int(size * (0.36 if len(profile.initials) > 1 else 0.44))), "bold"))


def import_picture(source, destination_dir, profile_id):
    """Copy a chosen image into the app's data folder and return the stored file name.

    With Pillow installed any common format works and the picture is cropped square.
    Without it, Tk can read only PNG and GIF files.
    """
    source = Path(source)
    if not source.is_file():
        raise ValueError("That picture file could not be found.")
    if source.stat().st_size > MAX_PICTURE_BYTES:
        raise ValueError("Choose a picture under 5 MB.")
    destination_dir = Path(destination_dir)
    name = f"profile_{profile_id}_{int(time.time() * 1000)}"
    try:
        destination_dir.mkdir(parents=True, exist_ok=True)
        try:
            from PIL import Image, ImageOps, UnidentifiedImageError
        except ImportError:
            Image = None
        if Image is not None:
            try:
                with Image.open(source) as picture:
                    square = ImageOps.fit(ImageOps.exif_transpose(picture).convert("RGBA"), (256, 256))
                    square.save(destination_dir / f"{name}.png")
            except (UnidentifiedImageError, OSError):
                raise ValueError("That file is not a picture Thrive can open.") from None
            return f"{name}.png"
        if source.suffix.lower() not in (".png", ".gif"):
            raise ValueError("Choose a PNG or GIF picture. (Install Pillow to use JPG files.)")
        try:
            tk.PhotoImage(file=str(source))
        except tk.TclError:
            raise ValueError("That file is not a picture Thrive can open.") from None
        shutil.copyfile(source, destination_dir / f"{name}{source.suffix.lower()}")
        return f"{name}{source.suffix.lower()}"
    except OSError:
        raise ValueError("Could not save the picture. Check that the data folder is writable.") from None


def delete_picture(destination_dir, file_name):
    """Best-effort removal of an old uploaded picture (only inside the avatar folder)."""
    if not file_name:
        return
    try:
        path = (Path(destination_dir) / file_name).resolve()
        if path.parent == Path(destination_dir).resolve() and path.is_file():
            path.unlink()
    except OSError:
        pass
