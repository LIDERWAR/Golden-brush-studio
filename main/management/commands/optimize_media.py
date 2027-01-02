import os
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from PIL import Image, ImageOps


PUBLIC_MEDIA_DIRS = ('home', 'materials', 'projects', 'gallery', 'articles')


def optimize_image_file(path: Path, max_dim: int = 1600, quality: int = 82, min_bytes: int = 220_000, dry_run: bool = False):
    """Resizes and lossy-optimizes a JPEG/PNG in place while keeping its exact filename."""
    ext = path.suffix.lower()
    if ext not in ('.jpg', '.jpeg', '.png'):
        return ('skip', 0, 0)

    old_size = path.stat().st_size
    if old_size <= min_bytes:
        # Still resize if wildly oversized dimensions
        try:
            with Image.open(path) as im:
                if max(im.size) <= max_dim:
                    return ('skip', old_size, old_size)
        except Exception:
            return ('error', old_size, old_size)

    try:
        with Image.open(path) as raw:
            im = ImageOps.exif_transpose(raw)
            w, h = im.size
            resized = False
            if max(w, h) > max_dim:
                im.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
                resized = True

            if ext in ('.jpg', '.jpeg'):
                if im.mode not in ('RGB', 'L'):
                    im = im.convert('RGB')
                save_kwargs = {
                    'format': 'JPEG',
                    'quality': quality,
                    'optimize': True,
                    'progressive': True,
                }
            else:
                # PNG: preserve alpha; only save if resized or compressible
                save_kwargs = {
                    'format': 'PNG',
                    'optimize': True,
                }

            if dry_run:
                return ('would_check' if not resized else 'would_resize', old_size, old_size)

            fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), suffix=ext)
            os.close(fd)
            tmp_path = Path(tmp_name)
            try:
                im.save(tmp_path, **save_kwargs)
                new_size = tmp_path.stat().st_size
                if new_size < old_size * 0.95:
                    os.chmod(tmp_path, 0o644)
                    os.replace(tmp_path, path)
                    return ('optimized', old_size, new_size)
                tmp_path.unlink(missing_ok=True)
                return ('unchanged', old_size, old_size)
            except Exception:
                tmp_path.unlink(missing_ok=True)
                raise
    except Exception:
        return ('error', old_size, old_size)


class Command(BaseCommand):
    help = 'Resize and compress oversized public JPEG/PNG images in MEDIA_ROOT (excluding portal/).'

    def add_arguments(self, parser):
        parser.add_argument('--max-dim', type=int, default=1600, help='Maximum width or height in px')
        parser.add_argument('--quality', type=int, default=82, help='JPEG quality (default: 82)')
        parser.add_argument('--min-kb', type=int, default=220, help='Skip files smaller than this (unless oversized)')
        parser.add_argument('--dry-run', action='store_true', help='Report files without modifying them')

    def handle(self, *args, **options):
        media_root = Path(settings.MEDIA_ROOT)
        max_dim = options['max_dim']
        quality = options['quality']
        min_bytes = options['min_kb'] * 1024
        dry_run = options['dry_run']

        total_old = 0
        total_new = 0
        optimized_count = 0
        skipped_count = 0
        error_count = 0

        for sub in PUBLIC_MEDIA_DIRS:
            sub_dir = media_root / sub
            if not sub_dir.exists():
                continue
            for path in sorted(sub_dir.rglob('*')):
                if not path.is_file():
                    continue
                status, old_size, new_size = optimize_image_file(
                    path,
                    max_dim=max_dim,
                    quality=quality,
                    min_bytes=min_bytes,
                    dry_run=dry_run,
                )
                total_old += old_size
                total_new += new_size
                if status == 'optimized':
                    optimized_count += 1
                    saved_pct = (1 - new_size / old_size) * 100 if old_size else 0
                    self.stdout.write(
                        f'OPT {path.relative_to(media_root)}: {old_size/1024:.1f}KB -> {new_size/1024:.1f}KB (-{saved_pct:.0f}%)'
                    )
                elif status == 'error':
                    error_count += 1
                    self.stderr.write(f'ERR {path.relative_to(media_root)}')
                else:
                    skipped_count += 1

        saved_mb = (total_old - total_new) / (1024 * 1024)
        self.stdout.write(
            self.style.SUCCESS(
                f'Done: optimized={optimized_count}, skipped/unchanged={skipped_count}, errors={error_count}, '
                f'total={total_old/1024/1024:.2f}MB -> {total_new/1024/1024:.2f}MB (saved {saved_mb:.2f}MB)'
            )
        )
