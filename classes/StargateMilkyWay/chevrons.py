from random import choice
from time import sleep

from electronics import HARDWARE_MODE_SERIE

class ChevronManager:

    def __init__(self, app):

        self.app = app
        self.log = app.log
        self.cfg = app.cfg
        self.audio = app.audio
        self.electronics = app.electronics

        self.chevrons = {}
        self.load_from_config()

    def load_from_config(self):
        # Retrieve the Chevron config and initialize the Chevron objects
        self.chevrons = {}
        for chevron_number in range(1,10):
            self.chevrons[chevron_number] = Chevron(self.app, self.electronics, chevron_number, self.audio, self.cfg, self.chevrons )

    def get( self, chevron_number ):
        return self.chevrons[int(chevron_number)]

    def get_status( self ):
        output = {}
        for index, chevron in self.chevrons.items():
            row = {}
            row['position'] = chevron.position
            row['led_state'] = chevron.led_state
            output[index] = row
        return output

    def all_off(self, sound_on=None):
        """
        A helper method to turn off all the chevrons
        :param sound_on: Set sound_on to 'on' if sound is desired when turning off a chevron light.
        :param chevrons: the dictionary of chevrons
        :return: Nothing is returned
        """
        for chevron in self.chevrons.values():
            if sound_on == 'on':
                chevron.off(sound_on='on')
            else:
                chevron.off()

    def all_lights_on(self):
        for chevron in self.chevrons.values():
            chevron.light_on()


class Chevron:
    """
    This is the class to create and control Chevron objects.
    The led_gpio variable is the number for the gpio pin where the led-wire is connected as an int.
    The motor_number is the number for the motor as an int.
    """

    def __init__(self, app, electronics, chevron_number, audio, cfg, chevrons):

        self.cfg = cfg
        self.audio = audio
        self.app = app
        self.log = app.log
        self.electronics = electronics
        self.chevron_number = chevron_number
        self.chevrons = chevrons

        # Retrieve Configurations
        # TODO: Move to allow config to change without restart
        self.audio_chevron_down_headstart = self.cfg.get("audio_chevron_down_headstart") #0.2
        self.chevron_down_throttle = self.cfg.get("chevron_down_throttle") #-0.65 # negative
        self.chevron_down_time = self.cfg.get("chevron_down_time") #0.1
        self.chevron_down_wait_time = self.cfg.get("chevron_down_wait_time") #0.35
        self.chevron_up_throttle = self.cfg.get("chevron_up_throttle") #0.65 # positive
        self.chevron_up_time = self.cfg.get("chevron_up_time") #0.2

        self.motor = self.electronics.get_chevron_motor(chevron_number)
        self.led = self.electronics.get_chevron_led(chevron_number)

        self.position = "unknown"
        self.led_state = False

    def cycle_outgoing(self):
        # Serie mode = only the 7th chevron moves.
        if self.electronics.hw_mode == HARDWARE_MODE_SERIE:
            ch7 = self.chevrons[7]
            if self.chevron_number == 7:
                self.audio.sound_start('chevron_lock')
            else:
                self.audio.sound_start('chevron_engage')
            sleep(0.250)
            ch7.light_on()
            sleep(0.500)
            ch7.lock()
            sleep(0.500)
            ch7.unlock()
            sleep(0.250)
            self.light_on()
            if self.chevron_number != 7:
                sleep(0.250)
                ch7.light_off()
            return
        
        self.move_down() # Motor down, light on
        self.move_up() # Motor up, light unchanged

    def move_down(self):
        ### Chevron Down ###
        self.audio.sound_start('chevron_1') # chev down audio
        sleep(self.audio_chevron_down_headstart)

        self.motor.throttle = self.chevron_down_throttle # Start the motor
        sleep(self.chevron_down_time) # Motor movement time
        self.motor.throttle = None # Stop the motor
        self.position = "unlocked"

        ### Turn on the LED ###
        sleep(self.chevron_down_wait_time) # wait time without motion
        self.audio.sound_start('chevron_3') # led on audio
        self.light_on()
        sleep(self.chevron_down_wait_time) # wait time without motion

    def move_up(self):
        ### Chevron Down ###
        self.audio.sound_start('chevron_2') # chev up audio
        self.motor.throttle = self.chevron_up_throttle # Start the motor
        sleep(self.chevron_up_time) # motor movement time
        self.motor.throttle = None # Stop the motor
        self.position = "locked"

    def lock(self):
        self.motor.throttle = self.chevron_up_throttle # Start the motor
        sleep(self.chevron_up_time) # motor movement time
        self.motor.throttle = None # Stop the motor
        self.position = "locked"

    def unlock(self):
        self.motor.throttle = self.chevron_down_throttle # Start the motor
        sleep(self.chevron_down_time) # Motor movement time
        self.motor.throttle = None # Stop the motor
        self.position = "unlocked"

    def light_on(self):
        if self.led:
            self.led.on()
        self.led_state = True
        
    def light_off(self):
        if self.led:
            self.led.off()
        self.led_state = False

    def incoming_on(self):
        self.light_on()
        self.audio.incoming_chevron()

    def off(self, sound=None):
        if sound == 'on':
            self.audio.sound_start(choice(self.audio.incoming_chevron_sounds))
        self.light_off()
