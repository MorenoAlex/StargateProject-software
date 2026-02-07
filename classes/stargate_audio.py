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

        # Force jack analogique une fois
        #subprocess.run(["amixer", "cset", "numid=3", "1"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        self.sounds = {}

        self.sounds['rolling_ring'] = {'file': self.init_wav_file("/roll.wav")}
        self.sounds['dialing_cancel'] = {'file': self.init_wav_file("/cancel.wav")}
        self.sounds['dialing_fail'] = {'file': self.init_wav_file("/dial_fail_sg1.wav")}

        self.sounds['wormhole_open'] = {'file': self.init_wav_file("/eh_usual_open.wav")}
        self.sounds['wormhole_established'] = {'file': self.init_wav_file("/wormhole-loop.wav")}
        self.sounds['wormhole_close'] = {'file': self.init_wav_file("/eh_usual_close.wav")}

        self.sounds['chevron_1'] = {'file': self.init_wav_file("/chev_usual_1.wav")}
        self.sounds['chevron_2'] = {'file': self.init_wav_file("/chev_usual_2.wav")}
        self.sounds['chevron_3'] = {'file': self.init_wav_file("/chev_usual_3.wav")}
        self.sounds['chevron_4'] = {'file': self.init_wav_file("/chev_usual_4.wav")}
        self.sounds['chevron_5'] = {'file': self.init_wav_file("/chev_usual_5.wav")}
        self.sounds['chevron_6'] = {'file': self.init_wav_file("/chev_usual_6.wav")}
        self.sounds['chevron_7'] = {'file': self.init_wav_file("/chev_usual_7.wav")}
        
        self.sounds['chevron_engage'] = {'file': self.init_wav_file("/chevron_engage.wav")}
        self.sounds['chevron_lock'] = {'file': self.init_wav_file("/chevron_lock.wav")}

        self.incoming_chevron_sounds = [
            'chevron_4',
            'chevron_5',
            'chevron_6',
            'chevron_7'
        ]

        self.random_clip = None

        self.volume = self.cfg.get('audio_volume')
        self.set_volume(self.volume)

    def init_wav_file(self, file_path):
        return str(self.sound_fx_root + "/" + file_path)

    def _play(self, wav_path):
        return subprocess.Popen(
            ["aplay", wav_path],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

    def sound_start(self, clip_name):
        if self.cfg.get('audio_enable'):
            try:
                self.sounds[clip_name]['obj'] = self._play(self.sounds[clip_name]['file'])
            except Exception:
                self.log.log("Failed to start audio file")

    def sound_stop(self, clip_name):
        if self.cfg.get('audio_enable'):
            proc = self.sounds[clip_name].get('obj')
            if proc:
                proc.terminate()

    def is_playing(self, clip_name):
        if self.cfg.get('audio_enable'):
            proc = self.sounds[clip_name].get('obj')
            if proc:
                return proc.poll() is None
        return False


    def incoming_chevron(self):
        if self.cfg.get('audio_enable'):
            try:
                self._play(choice(self.incoming_chevron_sounds)['file'])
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
            subprocess.run(['amixer', '-M', 'set', 'PCM', f'{self.volume}%'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
