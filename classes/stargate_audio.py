from os import listdir, path, walk
from random import choice
import subprocess

class StargateAudio:

    def __init__(self, app, base_path):

        self.log = app.log
        self.cfg = app.cfg
        self.galaxy_path = app.galaxy_path
        self.base_path = base_path

        self.sound_fx_root = base_path + "/soundfx/" + self.galaxy_path

        self._sounds = {}

        self._sounds['rolling_ring'] = {'file': self._init_file_path("/roll.wav"), 'loop': True}
        self._sounds['dialing_cancel'] = {'file': self._init_file_path("/cancel.wav")}
        self._sounds['dialing_fail'] = {'file': self._init_file_path("/dial_fail_sg1.wav")}

        self._sounds['wormhole_open'] = {'file': self._init_file_path("/eh_usual_open.wav")}
        self._sounds['wormhole_established'] = {'file': self._init_file_path("/wormhole-loop.wav"), 'loop': True}
        self._sounds['wormhole_close'] = {'file': self._init_file_path("/eh_usual_close.wav")}

        self._sounds['chevron_1'] = {'file': self._init_file_path("/chev_usual_1.wav")}
        self._sounds['chevron_2'] = {'file': self._init_file_path("/chev_usual_2.wav")}
        self._sounds['chevron_3'] = {'file': self._init_file_path("/chev_usual_3.wav")}
        self._sounds['chevron_4'] = {'file': self._init_file_path("/chev_usual_4.wav")}
        self._sounds['chevron_5'] = {'file': self._init_file_path("/chev_usual_5.wav")}
        self._sounds['chevron_6'] = {'file': self._init_file_path("/chev_usual_6.wav")}
        self._sounds['chevron_7'] = {'file': self._init_file_path("/chev_usual_7.wav")}
        
        self._sounds['chevron_engage'] = {'file': self._init_file_path("/chevron_engage.wav")}
        self._sounds['chevron_lock'] = {'file': self._init_file_path("/chevron_lock.wav")}
        
        self._sounds['sgc_alarm'] = {'file': self._init_file_path("/alarm/sgc_alarm.wav"), 'loop': True}
        self._sounds['sgc_offworld-alarm'] = {'file': self._init_file_path("/alarm/sgc_offworld-alarm.wav"), 'loop': True}

        self.incoming_chevron_sounds = [
            'chevron_1',
            'chevron_2',
            'chevron_3',
            'chevron_4',
            'chevron_6',
            'chevron_7'
        ]

        self.random_clip = None

        self.volume = self.cfg.get('audio_volume')
        self.set_volume(self.volume)

    def _init_file_path(self, file_path):
        return str(self.sound_fx_root + "/" + file_path)

    def _play(self, file_path, loop=False):
        self.log.log(f'Playing audio "{file_path}" (loop={loop})')
        cmd = ["play", file_path]
        if loop:
            cmd += ['repeat', '999999']
        return subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        
    def clip_exists(self, clip_name):
        return self._sounds.get(clip_name) is not None
    
    def setup_clip(self, clip_name, file, loop=False):
        print(self._sounds)
        self._sounds[clip_name] = { 'file': self._init_file_path(file), 'loop': loop }

    def sound_start(self, clip_name):
        if not self.cfg.get('audio_enable'):
            return
        if not self.clip_exists(clip_name):
            self.log.log(f'Failed to start clip "{clip_name}": clip does not exists.')
            return
        try:
            path = self._sounds[clip_name]['file']
            loop = self._sounds[clip_name].get('loop', False)
            self._sounds[clip_name]['obj'] = self._play(path, loop)
        except Exception as ex:
            self.log.log(f"Failed to start audio file : {ex}")
    
    def sound_stop(self, clip_name):
        if not self.cfg.get('audio_enable') or not self.clip_exists(clip_name):
            return
        proc = self._sounds[clip_name].get('obj')
        if proc:
            proc.terminate()

    def is_playing(self, clip_name):
        if not self.cfg.get('audio_enable') or not self.clip_exists(clip_name):
            return False
        proc = self._sounds[clip_name].get('obj')
        if proc:
            return proc.poll() is None
        return False

    def incoming_chevron(self):
        if not self.cfg.get('audio_enable'):
            return
        try:
            self._play(self._sounds[choice(self.incoming_chevron_sounds)]['file'])
        except Exception:
            self.log.log("Failed to start audio file")

    def play_random_clip(self, directory):

        """
        This function plays a random audio clip from the specified folder path. Must include trailing slash.
        :param path_to_folder: The path to the folder containing the audio clips as a string, including the trailing slash.
        :return: the play object is returned.
        """

        if not self.cfg.get('audio_enable'):
            return

        # Don't start playing another clip if one is already playing
        if self.random_clip_is_playing():
            return

        path_to_folder = self.sound_fx_root + "/" + directory
        rand_file = choice(listdir(path_to_folder))
        filepath = path.join(path_to_folder, rand_file)

        while not path.isfile(filepath):
            rand_file = choice(listdir(path_to_folder))
            filepath = path.join(path_to_folder, rand_file)

        try:
            self.random_clip = self._play(filepath)
        except Exception:
            self.log.log("Failed to start random audio clip")

    def random_clip_is_playing(self):
        try:
            return self.random_clip and self.random_clip.poll() is None
        except AttributeError: # If there's never been a clip playing, this will be None.
            return False

    def random_clip_wait_done(self):
        if self.random_clip_is_playing():
            self.random_clip.wait()

    def list_clips(self):
        clips = []
        path_to_folder = self.sound_fx_root
        for root, dirs, files in walk(path_to_folder):
            relative_path = root.replace(path_to_folder, '')
            file_names = [path.join(relative_path, item) for item in files]
            clips += file_names
        return clips

    def play_volume_click(self):
        """
        A short test sound to check the current volume.
        It uses the file /home/pi/sg1_v4/test/volume_beep.wav
        """
        if not self.cfg.get('audio_enable'):
            return

        try:
            wav_path = self.base_path + "/test/volume_beep.wav"
            self._play(wav_path)
        except Exception as e:
            self.log.log(f"Failed to play volume click: {e}")

    def set_volume(self, percent_value):
        """
        Attempt to set the audio volume level according to the percent_value.
        :param percent_value: an integer between 0 and 100. 65 seems good.
        :return: Nothing is returned.
        """

        # Update the config
        self.volume = percent_value
        self.cfg.set("audio_volume", self.volume)

        try:
            subprocess.run(['amixer', '-M', 'set', 'Headphone', f'{self.volume}%'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(['amixer', '-c', '0', '-M', 'set', 'PCM', f'{self.volume}%'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(['amixer', '-M', 'set', 'Speaker', f'{self.volume}%'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.log.log(f'Audio set to {self.volume}%')
        except Exception:
            self.log.log('Unable to set the volume.')

    def volume_up(self, step=5):
        # Increase, to a max of 100
        new_volume = min(self.volume + step, 100)
        self.set_volume(new_volume)

        # Play a short test sound
        self.play_volume_click()

    def volume_down(self, step=5):
        # Decrease, to a min of 0
        new_volume = max(self.volume - step, 0)
        self.set_volume(new_volume)

        # Play a short test sound at a lower volume
        self.play_volume_click()
