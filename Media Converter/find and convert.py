#!/usr/bin/env python3 

'''
    This script is designed to find video files in your drive and convert them into mp4 H.264 (AVC) or H.265 (HEVC)
    to save disk space while keeping the same name and location of the file. Files that are already in this format
    will remain untouched, allowing you to run this script in a cron job if you prefer.
'''

from pathlib import Path
from pprint import pprint
from datetime import datetime
import os, ffmpeg, sys, io, shutil


def get_settings():
    """ Returns Dictionary

        Set your preferences in this function. Returns the settings. 
    """
    settings = {}
    
    settings['filetypes'] = ('.avi', '.mp4', '.mov', '.mkv', '.mpg', '.wmv', '.mts', '.mp3', '.ogg', '.wma', '.flac', '.wav',)
    settings['starting_path'] = '/Users/spirosaliprantis/'
    settings['excluded_paths'] = ('.yarn', 'sources',)
    settings['mode'] = 'cron' # Choose between 'cron', 'script' modes
    
    return settings


def get_video_encoding():
    """ Returns Dictionary

        Set your video encoding preferences. Returns the video encoding settings.
    """
    video_settings = {} 
    video_settings['vcodec'] = 'libx265'
    video_settings['crf'] = '26'
    video_settings['preset'] = 'fast'
    video_settings['format'] = 'mp4'
    video_settings['video_bitrate'] = '1741000'
    return video_settings


def initialise():
    """
        Sets folder layout for the script operations.
    """
    pwd = os.getcwd()
    Path(pwd + '/temp').mkdir(parents=True, exist_ok=True)
    Path(pwd + '/log').mkdir(parents=True, exist_ok=True)


def get_filename(file):
    """ Returns String
        
        Returns just the filename without file extension.
    """
    path = os.path.dirname(os.path.abspath(file))
    return Path(file).stem


def get_filepath(file):
    """ Returns String
        
        Returns just the path of the file.
    """
    path = os.path.dirname(os.path.abspath(file))
    return path


def extract_media_meta(meta):
    """ Returns Dictionary
        
        Reads the data from ffmpeg and returns only the values that we are interested.
    """
    media_meta  = {}
    video       = {}
    audio       = {}

    for index,codec in enumerate(meta):
        if 'codec_type' in codec and codec['codec_type'] == 'video':
            video['codec_name']         = meta[index]['codec_name']
            video['codec_tag_string']   = meta[index]['codec_tag_string']
        elif 'codec_type' in codec and codec['codec_type'] == 'audio':
            audio['codec_name']         = meta[index]['codec_name']

    if video and video['codec_name'] != 'mjpeg':
        media_meta['video'] = video

    if audio:    
        media_meta['audio'] = audio

    return media_meta


def do_convert(media_meta):
    """ Returns mixed
        
        Checks if the file is using the latest codec.
    """
    # Output for Audio only
    if 'audio' in media_meta and 'video' not in media_meta:
        if media_meta['audio']['codec_name'] == 'mp3':
            return False
        else:
            return 'audio'    

    # Output for Video only
    if 'audio' not in media_meta and 'video' in media_meta:
        if media_meta['video']['codec_name'] == 'hevc':
            return False
        else:
            return 'video' 

    # Output for Video with Audio
    if 'audio' in media_meta and 'video' in media_meta:
        if media_meta['video']['codec_name'] == 'hevc' and media_meta['audio']['codec_name'] == 'aac':
            return False
        else:
            return 'audiovisual'


def convert_video_only(media):
    """
        Converts video only videos into appropriate format.
    """
    pwd = os.getcwd()

    original_path = get_filepath(media)

    # Handle the output file so that it overrides the existing one.
    new_filename = get_filename(media)
    new_filename = new_filename + '.mp4'

    video_preset = get_video_encoding()
    stream = ffmpeg.input(media)
    stream = ffmpeg.output(stream, pwd + '/temp/' + new_filename, vcodec=video_preset['vcodec'], crf=video_preset['crf'], preset=video_preset['preset'], video_bitrate=video_preset['video_bitrate'])
    ffmpeg.run(stream)

    delete_file(media, pwd + '/temp/' + new_filename)

    # We move converted file out of temp, to their original location
    shutil.move(pwd + '/temp/' + new_filename, original_path + '/' + new_filename)

    logger('Video file at: ' + media + ' has been updated with: ' + original_path + '/' + new_filename)


def convert_audio_only(media):
    """
        Converts audio only media files into appropriate format.
    """
    gain = analyse_audio(media)
    gain = str(gain)
    gain = gain + 'dB'

    original_filename = media

    # Handle the output file so that it overrides the existing one.
    new_media_filename = get_filename(media)
    new_media_path     = get_filepath(media)
    new_media          = new_media_path + '/' + new_media_filename + '.mp3'

    process = (
        ffmpeg
        .input(media)
        .filter('volume', gain)
        .output(new_media)
        .overwrite_output()
        .run()
    )

    # For audio files, we only convert all other than mp3 files, 
    # therefore the file wouldn't colide by placing it into the same directory.
    delete_file(original_filename, new_media)

    logger('Audio file at: ' + original_filename + ' has been updated with: ' + new_media)


def convert_audiovisoual(media):
    """
        Converts video with audio videos into appropriate format.
    """
    pwd = os.getcwd()
    
    original_path = get_filepath(media)

    # Handle the output file so that it overrides the existing one.
    new_filename = get_filename(media)
    new_filename = new_filename + '.mp4'

    video_preset = get_video_encoding()
    stream = ffmpeg.input(media)
    stream = ffmpeg.output(stream, pwd + '/temp/' + new_filename, vcodec=video_preset['vcodec'], crf=video_preset['crf'], preset=video_preset['preset'], video_bitrate=video_preset['video_bitrate'], acodec='aac', audio_bitrate='320k')
    ffmpeg.run(stream)

    delete_file(media, pwd + '/temp/' + new_filename)

    # We move converted file out of temp, to their original location
    shutil.move(pwd + '/temp/' + new_filename, original_path + '/' + new_filename)

    logger('Audiovisual file at: ' + media + ' has been updated with: ' + original_path + '/' + new_filename)


def delete_file(original_file, new_media):
    """
        Removes file after being converted.
    """
    if Path(new_media).is_file():
        # Finally we delete the original file.
        try:
            os.remove(original_file)
        except OSError as e:
            # If it fails, inform the user.
            print("Error: %s - %s." % (e.new_media, e.strerror))


def exclude_folders(settings, dirs):
    """
        Checks if a folder exists in the excluded ones and removes it from the list.
    """
    diff = set(settings['excluded_paths']) & set(dirs)
    if diff:
        for dir in diff:
            # Removing the dir from dirs means it won't iterate over it.
            dirs.remove(dir)


def logger(message):
    """
        Function to log all operations into a logfile.
    """
    date = datetime.today()
    date = date.strftime("%Y-%m-%d")
    path = os.getcwd()
    path = path + '/log/' + str(date) + '.log'
    
    with open(path, 'a') as file:
        file.write(message + '\n')


def analyse_audio(media):
    """ Returns Float

        Analyses audio and returns the amount of gain that needs to be adjusted.
    """
    max_vol = 0.0

    process = (
        ffmpeg
        .input(media)
        .filter('volumedetect')
        .output('/temp/volumedetect.mp3')
        .overwrite_output()
        .run_async(pipe_stdout=True, pipe_stderr=True)
    )

    err, analisis = process.communicate()

    # The return is in bytes object
    f = io.StringIO(analisis.decode('utf-8')).readlines()

    # we read bytes by line
    for line in f:
        if (line.find('max_volume') > -1):
            max_vol = line.split(":")
            max_vol = max_vol[1]
            max_vol = max_vol.split("dB")
            max_vol = float(max_vol[0].strip())

    if max_vol != 0.0:
        if max_vol > 0:
            max_vol = 0 - max_vol
        elif max_vol < 0:
            max_vol = abs(max_vol)

    return max_vol


def main():
    """
       Main script, searches recrusively, starting from the defined directory for media files that 
       do not meet the codec criteria and converts them one by one. 
    """
    initialise()
    settings = get_settings()

    for root, dirs, files in os.walk(settings['starting_path']):
        exclude_folders(settings, dirs)

        for file in files:
            media_probe = []

            if file.lower().endswith(settings['filetypes']):
                # Check what video format that file is.
                
                # read the audio/video file from the command line arguments
                media_file = os.path.join(root, file)
                
                try:
                    # Check if the file is writable using os.access()
                    if os.access(media_file, os.W_OK):
                        print(f"File '{media_file}' is writable.") 
                    else:
                        print(f"File '{media_file}' is not writable, skipping.")
                        continue
                except FileNotFoundError:
                    print(f"File '{media_file}' does not exist, skipping.")
                    continue
                except PermissionError:
                    print(f"You don't have permission to access or write to '{media_file}', skipping.")
                    continue

                media_probe     = ffmpeg.probe(media_file)["streams"]
                media_meta      = extract_media_meta(media_probe)
                convert         = do_convert(media_meta)
                
                if convert:
                    # decide how to convert the file
                    if convert == 'audio':
                        convert_audio_only(media_file)
                    elif convert == 'video':
                        convert_video_only(media_file)
                        # After converting one video, we exit till the next cron run.
                        if settings['mode'] == 'cron':
                            sys.exit()
                    elif convert == 'audiovisual':
                        convert_audiovisoual(media_file)
                        # After converting one video, we exit till the next cron run.
                        if settings['mode'] == 'cron':
                            sys.exit()
                else:
                    print('File at: ' + media_file + ' is already on the correct format.\n')
                    continue


if __name__ == "__main__":  
  main() 