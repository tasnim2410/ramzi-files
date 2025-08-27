import subprocess

class LoadFirmware:
    def __init__(self, bin_filename=None):
        self._bin = bin_filename

    @property
    def bin_filename(self):
        return self._bin

    @bin_filename.setter
    def bin_filename(self, path):
        self._bin = path

    def flash_firmware(self):
        print("Flashing firmware on IWR6843AOP...")
        command = (
            'ccs_base\\DebugServer\\bin\\DSLite flash '
            '-c user_files/configs/iwr6843AOP.ccxml '
            '-l user_files/settings/generated.ufsettings '
            '-e -f "user_files/images/' + self._bin + ',1"'
        )
        try:
            result = subprocess.run(command, shell=True, capture_output=True, text=True)
            print(result.stdout)  # Affiche la sortie de DSLite
            if result.returncode == 0:
                print("FIRMWARE FLASHED SUCCESSFULLY. Vérification rapide effectuée par défaut.")
            else:
                print(f"ERROR FLASHING FIRMWARE: {result.stderr}")
        except Exception as e:
            print(f"EXCEPTION DURING FLASH: {str(e)}")