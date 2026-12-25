import shutil
def ffmpeg():
    exe=shutil.which('ffmpeg')
    if exe:return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()
