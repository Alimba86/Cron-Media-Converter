# GENERAL
This script converts audio and video into a defined set of more modern formats, for example .wma -> .mp3 or .avi -> .mp4 It is designed with the intention to run as a cron job, in order to manage the load of video converting. Alternatively you could set different settings to it, and act as a terminal script processing all the files in one go. Running it with the default configuration it will convert all audio files into mp3 while it adjusts the gain of the file at 0db, for video files it will convert the first video file it finds into hvec mp4 and then exit, till the next time cron will run it. After each successfull conversion, it will replace the original file with the new one. 

# REQUIREMENTS
This script depends on Python 3 and ffmpeg-python library that need to be installed on the system in order for the script to operate properly.

# USAGE
**WARNING** Please configure the settings section before any usage. It allows to set which format types to convert, which mode the script would run and exclude specific folders.
After you set your settings, make sure that the 'find and convert.py' has execution permissions, and its folders are writable. Then simply run './find and convert.py'
