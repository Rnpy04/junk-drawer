
import subprocess
import shutil
from pathlib import Path


# ---------------- CONFIG ----------------

VIDEO_EXTENSIONS = {
    ".mp4", ".mkv", ".avi", ".mov",
    ".wmv", ".flv", ".webm", ".m4v",
    ".mpg", ".mpeg", ".3gp", ".ts",
    ".mts", ".m2ts", ".vob"
}

# Codec: H.265 (حجم کمتر)
VIDEO_CODEC = "libx265"

# هرچه CRF بالاتر باشد، حجم کمتر و افت کیفیت بیشتر است.
# H.265: معمولاً 26 تا 30
CRF = 28

# سرعت فشرده‌سازی: ultrafast تا veryslow
PRESET = "medium"

AUDIO_BITRATE = "128k"

OUTPUT_FOLDER = "_compressed"


# ----------------------------------------


def check_ffmpeg():
    if not shutil.which("ffmpeg"):
        raise RuntimeError(
            "FFmpeg نصب نیست یا در PATH قرار ندارد!"
        )


def format_size(size):
    return f"{size / (1024 * 1024):.2f} MB"


def compress_video(input_file, output_file):
    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-y",

        "-i", str(input_file),

        # انتخاب تصویر و تمام ترک‌های صوتی
        "-map", "0:v:0",
        "-map", "0:a?",

        # تنظیمات تصویر
        "-c:v", VIDEO_CODEC,
        "-preset", PRESET,
        "-crf", str(CRF),
        "-pix_fmt", "yuv420p",

        # تنظیمات صدا
        "-c:a", "aac",
        "-b:a", AUDIO_BITRATE,

        # حفظ متادیتا
        "-map_metadata", "0",

        # بهینه‌سازی پخش MP4
        "-movflags", "+faststart",

        str(output_file)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        if output_file.exists():
            output_file.unlink()

        raise RuntimeError(result.stderr[-1500:])

    return output_file.stat().st_size


def compress_folder(folder_path):
    check_ffmpeg()

    input_folder = Path(folder_path).expanduser().resolve()

    if not input_folder.is_dir():
        raise NotADirectoryError("پوشه ورودی معتبر نیست!")

    output_folder = input_folder / OUTPUT_FOLDER

    # پیدا کردن تمام فیلم‌ها، حتی داخل زیرپوشه‌ها
    video_files = [
        file
        for file in input_folder.rglob("*")
        if (
            file.is_file()
            and file.suffix.lower() in VIDEO_EXTENSIONS
            and output_folder not in file.parents
        )
    ]

    if not video_files:
        print("هیچ فایل ویدیویی پیدا نشد!")
        return

    total = len(video_files)

    print(f"\nFound {total} video files")
    print("Starting compression...\n")

    success = 0
    failed = 0
    total_before = 0
    total_after = 0

    for index, video in enumerate(video_files, start=1):

        relative_path = video.relative_to(input_folder)

        # جلوگیری از تداخل نام فایل‌های هم‌نام
        output_name = (
            f"{video.stem}_"
            f"{video.suffix[1:].lower()}_compressed.mp4"
        )

        output_file = (
            output_folder
            / relative_path.parent
            / output_name
        )

        before_size = video.stat().st_size

        print("=" * 55)
        print(f"[{index}/{total}] {video.name}")
        print(f"Original: {format_size(before_size)}")

        try:
            after_size = compress_video(
                video,
                output_file
            )

            total_before += before_size
            total_after += after_size

            saved = (
                (before_size - after_size)
                / before_size
            ) * 100 if before_size else 0

            print(f"Compressed: {format_size(after_size)}")
            print(f"Saved: {saved:.2f}%")

            success += 1

        except Exception as error:
            print(f"ERROR: {error}")
            failed += 1

    print("\n" + "=" * 55)
    print("COMPRESSION REPORT")
    print("=" * 55)

    print(f"Total files: {total}")
    print(f"Successful: {success}")
    print(f"Failed: {failed}")

    print(f"Original total: {format_size(total_before)}")
    print(f"Compressed total: {format_size(total_after)}")

    if total_before:
        saved = (
            (total_before - total_after)
            / total_before
        ) * 100

        print(f"Total size reduction: {saved:.2f}%")

    print(f"\nOutput folder: {output_folder}")


# ---------------- MAIN ----------------

if __name__ == "__main__":

    folder = input(
        "Enter video folder path: "
    ).strip().strip('"')

    compress_folder(folder)
