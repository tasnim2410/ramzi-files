from flash_firmware import *

flash = LoadFirmware()

flash.bin_filename = "radar.bin"

flash.flash_firmware()


