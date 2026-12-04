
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

VIDEO_CODEC = "hevc_nvenc"

VIDEO_OPTIONS = [
    "-preset", "p3",
    "-tune", "hq",
    "-rc", "vbr",
    "-cq", "28",
    "-b:v", "0"
]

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


# انتخاب نوع کارت گرافیک:
GPU_TYPE = "nvidia"  # nvidia / amd / intel

if GPU_TYPE == "nvidia":
    VIDEO_CODEC = "hevc_nvenc"
    VIDEO_OPTIONS = [
        "-preset", "p3",
        "-rc", "vbr",
        "-cq", "28",
        "-b:v", "0"
    ]

elif GPU_TYPE == "amd":
    VIDEO_CODEC = "hevc_amf"
    VIDEO_OPTIONS = [
        "-quality", "speed",
        "-rc", "cqp",
        "-qp_i", "28",
        "-qp_p", "28"
    ]

elif GPU_TYPE == "intel":
    VIDEO_CODEC = "hevc_qsv"
    VIDEO_OPTIONS = [
        "-preset", "veryfast",
        "-global_quality", "28"
    ]

else:
    raise ValueError("Unsupported GPU type")



import subprocess
from pathlib import Path


def compress_video(input_file, output_file):

    input_file = Path(input_file)
    output_file = Path(output_file)

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # تنظیمات NVENC برای RTX 3050
    encoder_options = [
        "-c:v", "hevc_nvenc",
        "-preset", "p3",
        "-tune", "hq",
        "-rc", "vbr",
        "-cq", "28",
        "-b:v", "0",

        # صدا
        "-c:a", "aac",
        "-b:a", "128k",

        # متادیتا
        "-map_metadata", "0",
        "-movflags", "+faststart",

        str(output_file)
    ]

    # ابتدا Decode با GPU، سپس در صورت نیاز با CPU
    for use_gpu_decode in (True, False):

        command = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel", "error",
            "-y"
        ]

        if use_gpu_decode:
            command += [
                "-hwaccel", "cuda",
                "-hwaccel_output_format", "cuda"
            ]

        command += [
            "-i", str(input_file),
            "-map", "0:v:0",
            "-map", "0:a?"
        ]

        if not use_gpu_decode:
            command += [
                "-pix_fmt", "yuv420p"
            ]

        command += encoder_options

        result = subprocess.run(
            command,
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            return output_file.stat().st_size

        if output_file.exists():
            output_file.unlink()

        if not use_gpu_decode:
            raise RuntimeError(
                result.stderr[-2000:]
            )

        print(
            f"GPU decoding failed for {input_file.name}; "
            "retrying with CPU decoding..."
        )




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
