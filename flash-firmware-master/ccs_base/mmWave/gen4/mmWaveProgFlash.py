import inspect
import sys
import time
import string
import struct
import serial
import zlib
from serial import SerialException

#import metaImage_lib
import binascii
# TEST: This is needed for testing without the EVM.
# We keep it in the files since we set some global variables
# in this file that are defined in serialStub.py
import serialStub
# ----- TEST
import os
import subprocess
import time


#----------TEST-------------
# Set to True for testing without the EVM (faster)
# Set to False for production and to flash to the EVM
#STUBOUT_VALUE = True
STUBOUT_VALUE = False
#----------TEST-------------

DEFAULT_SERIAL_BAUD_RATE            = 115200
DEFAULT_CHUNK_SIZE                  = 240
MAX_FILE_SIZE                       = 512*1024*1024
MAX_APP_FILE_SIZE                   = 5120*1024*1024
FILE_HEADERSIZE                     = 4
AWR_CANCEL_MSG = "Cancel request detected...Ceasing flashing operation."

Files = {
# "RadarSS_BUILD"            : struct.pack(">I",0),
# "CALIB_DATA"               : struct.pack(">I",1),
# "CONFIG_INFO"              : struct.pack(">I",2),
# "MSS_BUILD"                : struct.pack(">I",3),
"META_IMAGE1"              : struct.pack(">I",4),
"META_IMAGE2"              : struct.pack(">I",5),
"META_IMAGE3"              : struct.pack(">I",6),
"META_IMAGE4"              : struct.pack(">I",7)
}

# Parts information and file headers

# TODO: Change here for 6844
#AWRL6843_PART_NUM = "AWRL68"
IWRL6844_PART_NUM = "IWRL68"
AWRL6844_PART_NUM = "AWRL68"
# IWRL68xx_PART_NUM = "IWRL68"
# AWRL68xx_PART_NUM = "AWRL68"
# IWRL6888_PART_NUM = "IWRL68"
# AWRL6888_PART_NUM = "AWRL68"

PartNumSupported = [IWRL6844_PART_NUM,AWRL6844_PART_NUM]
#Add PartNums here for support
# PartNumSupported = [IWRL64xx_PART_NUM,AWRL64xx_PART_NUM,IWRL14xx_PART_NUM,AWRL14xx_PART_NUM,xWRL64xx_PART_NUM,xWRL14xx_PART_NUM]
# OlderFileFormatParts = [AWR12xx_PART_NUM, IWR12xx_PART_NUM, IWR14xx_PART_NUM, AWR14xx_PART_NUM]
# CONFIGFileParts = [IWR14xx_PART_NUM, AWR14xx_PART_NUM, AWR12xx_PART_NUM, IWR12xx_PART_NUM]

# AWR_PRE_PG3_KEY = "PrePG3"
# AWR_POST_PG3_KEY = "PostPG3"

# FileHeaders = {
# AWR_PRE_PG3_KEY :  {
# xWR12xx_PART_NUM : { "headers" : [0xB5500000,0x35500000,0xCA11BDA7,0xC0F1618F],
#                      "fileType" : ["RadarSS_BUILD","MSS_BUILD","CALIB_DATA","CONFIG_INFO"]
#                    },
# xWR14xx_PART_NUM : { "headers" : [0xB5500000,0x35500000,0xCA11BDA7,0xC0F1618F],
#                      "fileType" : ["RadarSS_BUILD","MSS_BUILD","CALIB_DATA","CONFIG_INFO"]
#                    },
# xWR16xx_PART_NUM : { "headers" : [0x5254534D],
#                      "fileType" : ["META_IMAGE1", "META_IMAGE2", "META_IMAGE3", "META_IMAGE4"]
#                    },
# xWR68xx_PART_NUM : { "headers" : [0x5254534D],
#                      "fileType" : ["META_IMAGE1", "META_IMAGE2", "META_IMAGE3", "META_IMAGE4"]
#                    },
# xWR18xx_PART_NUM : { "headers" : [0x5254534D],
#                      "fileType" : ["META_IMAGE1", "META_IMAGE2", "META_IMAGE3", "META_IMAGE4"]
#                    },
# xWRL64xx_PART_NUM : { "headers" : [0x5254534D],
#                      "fileType" : ["META_IMAGE1", "META_IMAGE2", "META_IMAGE3", "META_IMAGE4"]
#                    },                
#                    }, # end of PRE_PG3_KEY
# AWR_POST_PG3_KEY : {
# xWR12xx_PART_NUM : { "headers" : [0x5254534D],
#                      "fileType" : ["META_IMAGE1", "META_IMAGE2", "META_IMAGE3", "META_IMAGE4"]
#                    },
# xWR14xx_PART_NUM : { "headers" : [0x5254534D],
#                      "fileType" : ["META_IMAGE1", "META_IMAGE2", "META_IMAGE3", "META_IMAGE4"]
#                    },
# xWR16xx_PART_NUM : { "headers" : [0x5254534D],
#                      "fileType" : ["META_IMAGE1", "META_IMAGE2", "META_IMAGE3", "META_IMAGE4"]
#                    },
# xWR68xx_PART_NUM : { "headers" : [0x5254534D],
#                      "fileType" : ["META_IMAGE1", "META_IMAGE2", "META_IMAGE3", "META_IMAGE4"]
#                    },
# xWR18xx_PART_NUM : { "headers" : [0x5254534D],
#                      "fileType" : ["META_IMAGE1", "META_IMAGE2", "META_IMAGE3", "META_IMAGE4"]
#                    },
# xWRL64xx_PART_NUM : { "headers" : [0x5254534D],
#                      "fileType" : ["META_IMAGE1", "META_IMAGE2", "META_IMAGE3", "META_IMAGE4"]
#                    },              
#                    } # end of POST_PG3_KEY
# }
FileHeaders = {
    AWRL6844_PART_NUM:{
        "headers" : [0x5254534D],
        "fileType" : ["META_IMAGE1", "META_IMAGE2", "META_IMAGE3", "META_IMAGE4"]
    },
    IWRL6844_PART_NUM:{
    "headers" : [0x5254534D],
    "fileType" : ["META_IMAGE1", "META_IMAGE2", "META_IMAGE3", "META_IMAGE4"]
    }
}
# AWR_VERSION_PG1_14_12 = "07000600"
# AWR_VERSION_PG2_14_12 = "01000601"
# AWR_VERSION_PG1_16    = "08000602"
# xWRL64xx_VERSION      = "08000103"

# BootloaderVerPrePG3 = [AWR_VERSION_PG1_14_12, AWR_VERSION_PG2_14_12]
# StatusResponseVerNew = [xWRL64xx_VERSION]
Storages = {
"SDRAM"     : struct.pack(">I", 0),
"FLASH"     : struct.pack(">I", 1),
"SFLASH"    : struct.pack(">I", 2),
"EEPROM"    : struct.pack(">I", 3),
"SRAM"      : struct.pack(">I", 4)
}

AWR_BOOTLDR_OPCODE_ACK               = struct.pack("B", 0xCC)
AWR_BOOTLDR_OPCODE_NACK              = struct.pack("B", 0x33)
AWR_BOOTLDR_OPCODE_PING              = struct.pack("B", 0x20)
AWR_BOOTLDR_OPCODE_START_DOWNLOAD    = struct.pack("B", 0x21)
AWR_BOOTLDR_OPCODE_FILE_CLOSE        = struct.pack("B", 0x22)
AWR_BOOTLDR_OPCODE_GET_LAST_STATUS   = struct.pack("B", 0x23)
AWR_BOOTLDR_OPCODE_SEND_DATA         = struct.pack("B", 0x24)
AWR_BOOTLDR_OPCODE_SEND_DATA_RAM     = struct.pack("B", 0x26)
#AWR_BOOTLDR_OPCODE_DISCONNECT        = struct.pack("B", 0x27)
AWR_BOOTLDR_OPCODE_ERASE             = struct.pack("B", 0x28)
AWR_BOOTLDR_OPCODE_FILE_ERASE        = struct.pack("B", 0x2E)
AWR_BOOTLDR_OPCODE_GET_VERSION_INFO  = struct.pack("B", 0x2F)
AR_BOOTLDR_OPCODE_SWITCH_BAUD        = struct.pack("B", 0x27) #new one

AWR_BOOTLDR_SYNC_PATTERN             = struct.pack("B", 0xAA)

AWR_BOOTLDR_OPCODE_RET_SUCCESS             = struct.pack("B", 0x40)
AWR_BOOTLDR_OPCODE_RET_ACCESS_IN_PROGRESS  = struct.pack("B", 0x4B)
# to specify different device variants
AWR_DEVICE_IS_AWR12XX               = struct.pack("B", 0x00)
AWR_DEVICE_IS_AWR14XX               = struct.pack("B", 0x01)
AWR_DEVICE_IS_AWR16XX               = struct.pack("B", 0x03)
AWR_DEVICE_IS_AWR17XX               = struct.pack("B", 0x10)

# Range of progress indicator updates. 100 - 18
# 18 assumes 2 for initialization, 2 for shutdown,
# 2 for serial port opening/closing and 4 for file operation start messages +
# 8 for checking file headers
UNIFLASH_PROG_INDICATOR_RANGE     = 82
UNIFLASH_PROG_INDICATOR_B4_SHUTDOWN = 98
ERASE_PROG_VALUE                  = 4

# CCS-defined messaging levels
TRACE_LEVEL_FATAL = 3
TRACE_LEVEL_ERROR = 2
TRACE_LEVEL_WARNING = 1
TRACE_LEVEL_INFO = 0
TRACE_LEVEL_DEBUG = -1
TRACE_LEVEL_ACTIVITY = TRACE_LEVEL_INFO
FLASHPYTHON_DEBUG_LEVEL = 255

# Original values for verbosity control
#TRACE_LEVEL_ERROR = 1
#TRACE_LEVEL_ACTIVITY = 2
#TRACE_LEVEL_INFO = 3
#TRACE_LEVEL_DEBUG = 4

ROM_VERSION = 1.0
RUN_COUNT = 0
IGNORE_BYTE_CONDITION = True  # to Ignore reading 2 bytes in most conditions
IS_FILE_ALLOCATED     = False # to check if SFLASH file allocation done or not
CHIP_VARIANT          = "CC"

# Keys from Uniflash UI
COMPORT_KEY     = 'COMPort'
MEMSELECT_KEY   = 'MemSelectRadio'
PARTNUM_KEY     = 'partnum'
DOWNLOADFORMAT_KEY = 'DownloadFormat'

# Class for file information. The information from the Uniflash
# application is copied into this object since we can then edit
# these entries, and more specifically, add a new entry. The
# entry is needed for the automatic download of the CONFIG file for
# PG <= 2.0 xWR14xx and xWR12xx devices

class FilesObject(object):
    file_offset = 0
    fileSize = 0
    order = 0
    path = ""

    def __init__(self, path, order):
        self.path = path
        self.order = order
        self.file_offset = 0
        self.fileSize = 0

class BootLdr:

    def __init__(self, cls, com_port,trace_level=0):
        self.callbackClass=cls
        self.com_port = com_port
        self.baudrate = DEFAULT_SERIAL_BAUD_RATE 
        self.chunksize = DEFAULT_CHUNK_SIZE
        self.FileList = Files
        self.StorageList = Storages
        self.trace_level = trace_level
        #self._trace_msg(TRACE_LEVEL_ERROR, "Trace_level = %d"%(trace_level))
        self.IGNORE_BYTE_CONDITION = IGNORE_BYTE_CONDITION
        self.IS_FILE_ALLOCATED = False
        self.MAX_APP_FILE_SIZE = MAX_APP_FILE_SIZE
        self.CHIP_VARIANT = CHIP_VARIANT
        self.ROM_VERSION = ROM_VERSION
        #status response payload in 8
        self.cmdStatusSize = 8
        self.connected = False
        self.progPercentage = 0
        self.imageProgCntList = {}
        # self.PG3OrLater = False
        self.progMessage =""
        self.partNum = ""
        self.cancelRequested = False
        
        # Flash header Related initialization

        self.flashHeaderMagWord = int(0xF15E8D63)
        self.bootImageLoadIndex = int(0x01010101)
        self.bootIndex1 = 0
        self.bootIndex2 = 0
        self.bootIndex3 = 0
        self.bootIndex4 = 0
        self.bootIndex5 = 0
        self.bootIndex6 = 0
        self.bootIndex7 = 0
        self.bootIndex8 = 0

        self.Reserved5 = 0 * 20
        self.flashHeaderFlashingPadding = 0 * 8
        self.flashHeaderFlashingCRC32 = 0
        self.flashHeaderFlashingReserved = 0 * 4
        

        #----------TEST-------------
        # TEST: For debug without an EVM, set the STUBOUT_VALUE variable above
        # to True
        self.stubOut = STUBOUT_VALUE
        #----------TEST-------------
        self._trace_msg(TRACE_LEVEL_DEBUG, "===>" + self.__class__.__name__ + " init complete")

    def _update_prog_msg(self,updateStr,incPercent):
        if (self.callbackClass != ''):
            newProgPercent = self.progPercentage + incPercent
            if (newProgPercent > UNIFLASH_PROG_INDICATOR_B4_SHUTDOWN):
                newProgPercent = UNIFLASH_PROG_INDICATOR_B4_SHUTDOWN
                self._trace_msg(TRACE_LEVEL_DEBUG, "Progress bar maxed out!!")
            # To be able to update the progress indicator, but not the message,
            # allow for the calling method to specify "". If "" is specified,
            # the previous message stored in the instance will be used. Otherwise,
            # the new string will be used.
            if (updateStr == ""):
                stringToSend = self.progMessage
            else:
                stringToSend = updateStr
                # Save the string used for later use.
                self.progMessage = updateStr
            self.callbackClass.update_progress(str(stringToSend), newProgPercent)
            self.update_prog_percentage(newProgPercent)

    def _trace_msg(self,level,msgStr):
        if (self.callbackClass != ''):
            if (level >= self.trace_level):
                if (level == TRACE_LEVEL_DEBUG):
                    level=FLASHPYTHON_DEBUG_LEVEL
                self.callbackClass.push_message(str(msgStr), level)
        else:
            if (level >= self.trace_level):
               print ("%s"%(msgStr))

    def _checkForCancel(self):
        if (self.callbackClass != ''):
            status = self.callbackClass.check_is_cancel_set()
            self.cancelRequested = True
        else:
            status = False
        return status

    def _comm_open(self):
        self._trace_msg(TRACE_LEVEL_DEBUG,"--> Entering _comm_open method")
        if(self._is_connected()):
            self._trace_msg(TRACE_LEVEL_DEBUG,"<-- Exiting _comm_open method")
            return True
        if (self.stubOut is False):
            try:
                self.comm = serial.Serial(port=self.com_port, baudrate=self.baudrate, timeout=10)
            except SerialException:
                self._trace_msg(TRACE_LEVEL_ERROR, "Serial port %s"%(self.com_port) + " specified does not exist, is already open, or permission is denied!!")
                self._trace_msg(TRACE_LEVEL_ERROR, "!! Aborting operation!!")
                self._trace_msg(TRACE_LEVEL_DEBUG,"<-- Exiting _comm_open method")
                return False
        #----------TEST-------------
        # TEST: For testing without an EVM, be sure to uncomment the
        # following 2 lines.
        else:
            self.comm = serialStub.SerialStub(port=self.com_port, baudrate=self.baudrate, timeout=6)
        #----------TEST-------------
        if self.comm.isOpen():
            #Serial.flushInput() is deprecated to Serial.reset_input_buffer()
            self.comm.reset_input_buffer()
            self.connected = True
            self._trace_msg(TRACE_LEVEL_DEBUG,"COM port opened.")
            self._trace_msg(TRACE_LEVEL_DEBUG,"<-- Exiting _comm_open method")
            return True
        else:
            self._trace_msg(TRACE_LEVEL_ERROR,"!!! Error opening the COM port!!!")
            self._trace_msg(TRACE_LEVEL_DEBUG,"<-- Exiting _comm_open method")
            return False

    def _comm_close(self):
        self._trace_msg(TRACE_LEVEL_DEBUG,"--> Entering _comm_close method")
        if(self._is_connected()):
            self.comm.close()
            self.connected = False
            self._trace_msg(TRACE_LEVEL_DEBUG, "COM port closed.")
            self.comm = None
        self._trace_msg(TRACE_LEVEL_DEBUG,"<-- Exiting _comm_close method")

    def _is_connected(self):
        return self.connected

    def _send_packet(self,data):
        self._trace_msg(TRACE_LEVEL_DEBUG, "-----> Send packet")
        checksum = 0
        for b in data:
            checksum += b
        msgSize = len(data)+2
        sMsgSize = struct.pack(">H",msgSize)
        sChecksum = struct.pack("B",checksum & 0xff)
        self.comm.write(AWR_BOOTLDR_SYNC_PATTERN)
        self.comm.write(sMsgSize)
        self.comm.write(sChecksum)
        self.comm.write(data)
        self._trace_msg(TRACE_LEVEL_DEBUG, "<----- Send packet")

    def _receive_packet(self, Length):
        self._trace_msg(TRACE_LEVEL_DEBUG, "----->Receive packet")
        #if (self.IGNORE_BYTE_CONDITION is False):
        #    Header1 = self.comm.read(2)
        Header = self.comm.read(3)
        PacketLength , CheckSum  = struct.unpack(">HB", Header)
        PacketLength -= 2 # Compensate for the header
        if (Length != PacketLength):
            self._trace_msg(TRACE_LEVEL_DEBUG, "Requested length={:d}, actual={:d}".format(Length, PacketLength))
            self._trace_msg(TRACE_LEVEL_FATAL, "Error, Mismatch between requested and actual packet length: act {:d}, req {:d}".format(PacketLength, Length))
        Payload = self.comm.read(PacketLength)
        if (len(Payload) != Length):
            self._trace_msg(TRACE_LEVEL_FATAL, "Error, time-out while receiving packet's payload")
        self.comm.write(AWR_BOOTLDR_OPCODE_ACK) # Ack the packet
        CalculatedCheckSum=0
        for byte in Payload:
            CalculatedCheckSum += byte
        CalculatedCheckSum &= 0xFF
        if (CalculatedCheckSum != CheckSum):
            self._trace_msg(TRACE_LEVEL_ERROR, "Calculated: 0x{:x}.  Received: 0x{:x}".format(CalculatedCheckSum, CheckSum))
            self._trace_msg(TRACE_LEVEL_FATAL, "Checksum error on received packet")
        else:
            self._trace_msg(TRACE_LEVEL_DEBUG, "Calculated and Received CheckSum: 0x{:x}.".format(CalculatedCheckSum))
        self._trace_msg(TRACE_LEVEL_DEBUG, "<----- Receive packet")
        return Payload

    def _read_ack(self):
        self._trace_msg(TRACE_LEVEL_DEBUG, "-----> Waiting for ACK message from device.")
        # Each ACK message has a length and checksum
        # Read the length in a loop in case there is a chance of
        # a time-out on read waiting for the ACK message.
        length = ''
        while (length == ''):
            length = self.comm.read(2)
        chksum = self.comm.read(1)
        self.comm.read(1) # 0x00
        a = self.comm.read(1)
        status = False
        while (not ((a == AWR_BOOTLDR_OPCODE_ACK) or (a == AWR_BOOTLDR_OPCODE_NACK))):
            a = self.comm.read(1)
        self._trace_msg(TRACE_LEVEL_DEBUG,"Checking message from device:")
        if (a == AWR_BOOTLDR_OPCODE_ACK):
            self._trace_msg(TRACE_LEVEL_DEBUG,"*** Received ACK ***")
            status = True
        elif (a == AWR_BOOTLDR_OPCODE_NACK):
            self._trace_msg(TRACE_LEVEL_DEBUG,"*** Received NACK ***")
            status = False
        else:
            self._trace_msg(TRACE_LEVEL_ERROR,"XXXX Received unexpected data!!!XXXX")
            status = False
        self._trace_msg(TRACE_LEVEL_DEBUG, "<----- Done waiting for ACK message from device.")
        return status

    def _read_ack_with_cancel_check(self):
        self._trace_msg(TRACE_LEVEL_DEBUG, "-----> Waiting for ACK message from device - w/ cancel check.")
        # Read the length in a loop in case there is a chance of
        # a time-out on read waiting for the ACK message.
        length = ''
        outerCount = 0
        c = False
        while ((c is False) and (outerCount < 10)):
            innerCount = 0
            while ((length == '') and (innerCount < 2)):
                length = self.comm.read(2)
                innerCount += 1
            c = self._checkForCancel()
            if (length != ''):
                break
            outerCount += 1
        if (c is True):
            self._trace_msg(TRACE_LEVEL_INFO, AWR_CANCEL_MSG)
            status = False
        elif (length == ''):
            self._trace_msg(TRACE_LEVEL_ERROR, "Initial response from the device was not received. Please power cycle device before re-flashing.")
            status = False
        else:
            # Continue to read the rest of the ACK message
            chksum = self.comm.read(1)
            self.comm.read(1) # 0x00
            a = self.comm.read(1)
            while not ((a == AWR_BOOTLDR_OPCODE_ACK) or (a == AWR_BOOTLDR_OPCODE_NACK)):
                a = self.comm.read(1)
            self._trace_msg(TRACE_LEVEL_DEBUG,"Checking message from device:")
            if (a == AWR_BOOTLDR_OPCODE_ACK):
                self._trace_msg(TRACE_LEVEL_DEBUG,"*** Received ACK ***")
                status = True
            elif (a == AWR_BOOTLDR_OPCODE_NACK):
                self._trace_msg(TRACE_LEVEL_DEBUG,"*** Received NACK ***")
                status = False
            else:
                self._trace_msg(TRACE_LEVEL_ERROR,"XXXX Received unexpected data!!!XXXX")
                status = False
        self._trace_msg(TRACE_LEVEL_DEBUG, "<----- Done waiting for ACK message from device w/ cancel check.")
        return status

    def _send_command(self,data):
        self._trace_msg(TRACE_LEVEL_DEBUG,"send command")
        self._send_packet(data)
        ackStatus = self._read_ack()
        if(not ackStatus):
            self._send_packet(AWR_BOOTLDR_OPCODE_GET_LAST_STATUS)
            #self._trace_msg(TRACE_LEVEL_ACTIVITY, "Cmd Size" + str(self.cmdStatusSize))
            retStatus = self._receive_packet(self.cmdStatusSize)
            value = int.from_bytes(retStatus,"little")
            self._trace_msg(TRACE_LEVEL_ERROR,"Nack Received, Err Code: " + self._get_hex_string(value))
        return ackStatus
# TODO: Change here for 6844
    def _send_start_download(self,offset_address,file_size,max_size,mirror_enabled,storage):
        self._trace_msg(TRACE_LEVEL_DEBUG,"->Send start download command")
        data = AWR_BOOTLDR_OPCODE_START_DOWNLOAD + \
            struct.pack(">I",file_size) + Storages[storage] + \
            struct.pack(">I",offset_address) + struct.pack(">I",mirror_enabled)
        self._send_command(data)
        return True
    def _send_start_download_6844(self,offset_address,file_size,max_size,mirror_enabled,storage):
        self._trace_msg(TRACE_LEVEL_DEBUG,"->Send start download command")
        data = AWR_BOOTLDR_OPCODE_START_DOWNLOAD + \
            struct.pack(">I",file_size) + Storages[storage] + \
            struct.pack(">I",offset_address) + struct.pack(">I",mirror_enabled)
        self._send_command(data)
        return True
#sks: Changes here for 6844
    def _send_file_close(self,storage):
        self._trace_msg(TRACE_LEVEL_DEBUG,"-->Send file close command")
        data = AWR_BOOTLDR_OPCODE_FILE_CLOSE + \
               Storages[storage] 
        self._send_command(data)
        self._trace_msg(TRACE_LEVEL_DEBUG,"<-- Send file close command")
        return True
#sks:
    def _send_file_close_6844(self,storage):
        self._trace_msg(TRACE_LEVEL_DEBUG,"-->Send file close command")
        data = AWR_BOOTLDR_OPCODE_FILE_CLOSE + \
               Storages[storage] 
        self._send_command(data)
        self._trace_msg(TRACE_LEVEL_DEBUG,"<-- Send file close command")
        return True
    def _get_hex_string(self,value):
        hexString = hex(value)
        hexString = hexString[2:]
        while(len(hexString) < 16):
            hexString = "0" + hexString
        return "0x" + hexString
#sks: Changes here for 6844
    def _send_SRAM_file_close_command(self, storage):
        self._trace_msg(TRACE_LEVEL_DEBUG,"Send SRAM file close command")
        data = AWR_BOOTLDR_OPCODE_FILE_CLOSE + \
               Storages[storage] # SRAM
        self._send_packet(data)
        ackStatus = self._read_ack()
        #self._send_packet(AWR_BOOTLDR_OPCODE_GET_LAST_STATUS)
        retStatus = self._receive_packet(8)
        value = int.from_bytes(retStatus,"little")
        if(value != 0):
            self._trace_msg(TRACE_LEVEL_INFO, "MetaImage Download Err Code: " + self._get_hex_string(value))
        else:
            self._trace_msg(TRACE_LEVEL_INFO, "SRAM Download Success")
        self._trace_msg(TRACE_LEVEL_DEBUG,"Send SRAM file close command")
        return ackStatus 
#sks:
    def _send_SRAM_file_close_command_6844(self, storage):
        self._trace_msg(TRACE_LEVEL_DEBUG,"---> Send SRAM file close command")
        data = AWR_BOOTLDR_OPCODE_FILE_CLOSE + \
               Storages[storage] # SRAM
        #SKS new
        self._send_command(data)
        self._trace_msg(TRACE_LEVEL_DEBUG,"<-- Send SRAM file close command")

        return True
        
        #old code Commented
            # self._send_packet(data)
            # ackStatus = self._read_ack()
            # #self._send_packet(AWR_BOOTLDR_OPCODE_GET_LAST_STATUS)
            # retStatus = self._receive_packet(8)
            # value = int.from_bytes(retStatus,"little")
            # if(value != 0):
            #     self._trace_msg(TRACE_LEVEL_INFO, "MetaImage Download Err Code: " + self._get_hex_string(value))
            # else:
            #     self._trace_msg(TRACE_LEVEL_INFO, "SRAM Download Success")
            # self._trace_msg(TRACE_LEVEL_DEBUG,"Send SRAM file close command")
            # return ackStatus 
    def _send_chunk(self,buff,bufflen):
        self._trace_msg(TRACE_LEVEL_DEBUG,"--> Send chunk")
        data = AWR_BOOTLDR_OPCODE_SEND_DATA + buff
        return self._send_command(data)

    def _send_chunkRAM(self,buff,bufflen):
        self._trace_msg(TRACE_LEVEL_DEBUG,"--> Send chunkRAM")
        data = AWR_BOOTLDR_OPCODE_SEND_DATA_RAM + buff
        return self._send_command(data)

    def _getFileHeaderList(self):
        return FileHeaders[self.partNum[0:6]]["headers"]

    def _getFileTypeList(self):
        return FileHeaders[self.partNum[1:6]]["fileType"]

    #******************* APIs *******************

    def connect_with_reset(self, timeout, com_port, reset_command, baudrate):
        #self._trace_msg(TRACE_LEVEL_ACTIVITY,"Configure SOP")
        #self.configureSOP('AR-MB-EVM-1_FD01')
        #self._trace_msg(TRACE_LEVEL_ACTIVITY,"Configure NRESET")
        #self.configureReset('AR-MB-EVM-1_FD01')
        # Initialize status to success
        passed = True
        self._trace_msg(TRACE_LEVEL_DEBUG,"->Entering connect_with_reset method")
        self._trace_msg(TRACE_LEVEL_ACTIVITY,"Reset connection to device")
        # Keep the trace_level the same as before.
        trace_level = self.trace_level
        self.__init__(self.callbackClass, com_port,trace_level)
        if (self._comm_open()):
            self._trace_msg(TRACE_LEVEL_INFO,"Set break signal")
            self._update_prog_msg("Opening COM port %s..."%(self.com_port), 1)
            self.comm.timeout = timeout # For this command only since port is closed @ the end
            #print "VERSION is %d" %(sys.version_info[0])
            if (sys.version_info[0] >= 2):
                self.comm.break_condition = True
            else:
                self.comm.setBreak(True)
            time.sleep(0.100)
            if (reset_command != ""):
                subprocess.call(reset_command)
            if (self._read_ack_with_cancel_check()):
                self._trace_msg(TRACE_LEVEL_ACTIVITY,"Connection to COM port succeeded. Flashing can proceed.")
                self._update_prog_msg("Connected to COM port.", 1)
                if (sys.version_info[0] >= 2):
                    self.comm.break_condition = False
                else:
                    self.comm.setBreak(False)
                passed = True
            else:
                if (self.cancelRequested is False):
                    self._trace_msg(TRACE_LEVEL_ERROR,"Failure: Recheck that correct COM port was provided or power cycle the device.")
                passed = False
            self._comm_close()
            self._trace_msg(TRACE_LEVEL_DEBUG,"Exit bootldr connect")

        else:
            #self._trace_msg(TRACE_LEVEL_ERROR,"Failed during connection. Please check if COM port %s is correct."%(self.com_port))
            passed = False
        self._trace_msg(TRACE_LEVEL_DEBUG,"<- Exiting connect_with_reset method")
        return passed

    def skip_connect(self):
        self.connected = True

    def connect(self, timeout, com_port, baudrate):
        self._trace_msg(TRACE_LEVEL_ACTIVITY,"Connecting to COM Port %s"%(com_port) + "...")
        return self.connect_with_reset(timeout,com_port,"",baudrate)
    
    #sks new addition
    def reinit(self,baudrate,com_port):
        self._trace_msg(TRACE_LEVEL_ACTIVITY,"Reinit for New baudrate")
        # Keep the trace_level the same as before.
        trace_level = self.trace_level
        self.__init__(self.callbackClass,com_port,baudrate,trace_level)

    def disconnect(self):
        self._trace_msg(TRACE_LEVEL_DEBUG,"-> Entering disconnect method")
        self._trace_msg(TRACE_LEVEL_ACTIVITY,"Disconnecting from device on COM port %s"%(self.com_port) + "...")
        self._update_prog_msg("Disconnecting from device on COM port %s ..."%(self.com_port), 1)
        self._comm_close()
        self._trace_msg(TRACE_LEVEL_DEBUG,"<- Exit disconnect method")

    def GetVersion(self):
        self._trace_msg(TRACE_LEVEL_DEBUG,"-> Entering GetVersion method")
        self._trace_msg(TRACE_LEVEL_ACTIVITY,"Reading device version info...")
        if (self._comm_open()):
            #----------TEST-------------
            # To properly emulate bootloader behaviour for the GET VERSION
            # request, indicate that we are in the function now. Otherwise,
            # valid file data could trigger the special get version code
            # in the serialStub class.

            serialStub.GETVERSION_CALLED = True
            #----------TEST-------------
            self._trace_msg(TRACE_LEVEL_DEBUG, "Connected to device to get version")
            data = AWR_BOOTLDR_OPCODE_GET_VERSION_INFO
            self._send_packet(data)
            self._trace_msg(TRACE_LEVEL_DEBUG, "GET_VERSION code send packet completed.")
            Status = self._read_ack()
            self._trace_msg(TRACE_LEVEL_DEBUG, "Response from device obtained.")
            RetValue = ""
            try:
                if (Status is False):
                    self._trace_msg(TRACE_LEVEL_DEBUG, "!!! Version read was not successful !!!")
                    return RetValue
                Length = struct.unpack(">H", self.comm.read(2))[0]
                #self._trace_msg(TRACE_LEVEL_DEBUG, str("Length of the Version Info = %d"%(Length)))
                crcRead = self.comm.read(1) # Read the checksum
                checkSum = struct.unpack("B",crcRead)[0]
                #self._trace_msg(TRACE_LEVEL_DEBUG, "Reading Version...")
                # Removing header from consideration in length value
                Length -= 2
                # read the actual version
                versionRead = self.comm.read(Length)
                #self._trace_msg(TRACE_LEVEL_DEBUG, "Version read successfully...")
                calculatedCheckSum=0
                for byte in versionRead:
                    calculatedCheckSum += byte
                calculatedCheckSum &= 0xFF
                if (calculatedCheckSum != checkSum):
                    self._trace_msg(TRACE_LEVEL_ERROR, "Version checksum Calculated: 0x{:x}.  Received: 0x{:x}".format(calculatedCheckSum, checkSum))
                    self._trace_msg(TRACE_LEVEL_FATAL, "Checksum error on received packet")
                    return RetValue
                else:
                    self._trace_msg(TRACE_LEVEL_DEBUG, "Version Calculated and Received CheckSum: 0x{:x}.".format(calculatedCheckSum))
                versionData = binascii.b2a_hex(versionRead)
                self.comm.write(AWR_BOOTLDR_OPCODE_ACK) # Ack the version packet
                #self._trace_msg(TRACE_LEVEL_DEBUG, str("RAW Version Info = %s"%(versionData)))
                convertVersion = versionData[0:8]
                self._trace_msg(TRACE_LEVEL_DEBUG, str("Truncated Version Info = %s"%(convertVersion)))
                #----------TEST-------------
                # To properly emulate bootloader behaviour for the GET VERSION
                # request, indicate that we are in the function now. Otherwise,
                # valid file data could trigger the special get version code
                # in the serialStub class.
                serialStub.GETVERSION_CALLED = False
                #----------TEST-------------
                RetValue = convertVersion
            except:
                pass
            finally:
                self._comm_close()
                self._trace_msg(TRACE_LEVEL_DEBUG, "Closing connection to device")
        else:
            self._trace_msg(TRACE_LEVEL_ERROR,"Cannot open serial port. Try again.")
        self._trace_msg(TRACE_LEVEL_DEBUG,"<- Exit GetVersion method")
        return RetValue
    
    # TODO: Flash header download added
    def download_flashheader_file(self,offset_address,storage,databuff):
        self._trace_msg(TRACE_LEVEL_DEBUG, "--->Entering Flash_headerfile writing")
        bufflen = len(databuff)  #byte array length
        max_size = 0
        mirror_enabled=0
        result=True

        if databuff != b"":
            if (self._comm_open()):
                if (self._send_start_download(offset_address,bufflen,max_size,mirror_enabled,storage)):
                        if (storage != "SRAM"):
                            sendStatus = self._send_chunk(databuff,bufflen)
                            if (sendStatus == False):
                                result = False
            else:
                self._trace_msg(TRACE_LEVEL_ERROR,"Failure while trying to connect...")
                result = False

            if(result):
                self._send_file_close(storage)

            self._comm_close()
        else:
            self._trace_msg(TRACE_LEVEL_ERROR,"Flash header byte array is empty")
            result = False

        return result
    
                          
    def download_file(self,filename,file_id,mirror_enabled,max_size,storage, imageProgList):
        self._trace_msg(TRACE_LEVEL_DEBUG, "->Entering download_file method")
        fSize = os.path.getsize(filename)
        result = True
        #Payload size is genralized to 8, previously 4 for SRAM and 1 for SFLASH
        self.cmdStatusSize = 8
        self._trace_msg(TRACE_LEVEL_ACTIVITY,"Downloading [%s] size [%d]"%(file_id,fSize))
        if (fSize>0) and (fSize < MAX_FILE_SIZE):
            if (max_size < fSize):
                max_size = fSize
            try:
                fSrc = open(filename,"rb")
            except IOError:
                self._trace_msg(TRACE_LEVEL_FATAL, "Unable to open the file. Please double-check the name and path")
                return False
            if (self._comm_open()):
                self._update_prog_msg("Downloading [%s] size [%d]..."%(file_id,fSize),1)
                if (self._send_start_download(file_id,fSize,max_size,mirror_enabled,storage)):
                    # counters to 0
                    offset = 0
                    spacingCnt = 0
                    # Get the counter limit values that determines spacing
                    # of update progress messages.
                    spacingCntLimit = imageProgList[0]
                    # Amount by which to increase percentage with each
                    # update_prog_msg call.
                    percentIncr = imageProgList[1]
                    while (offset < fSize):
                        buff = fSrc.read(self.chunksize)
                        bufflen = len(buff)
                        if (storage == "SRAM"):
                            sendStatus = self._send_chunkRAM(buff,bufflen)
                            if (sendStatus == False):
                                result = False
                                break
                        else:
                            sendStatus = self._send_chunk(buff,bufflen)
                            if (sendStatus == False):
                                result = False
                                break
                        spacingCnt += 1
                        if (spacingCnt == spacingCntLimit):
                            spacingCnt = 0
                            self._update_prog_msg("", percentIncr)
                        offset += bufflen
                        c = self._checkForCancel()
                        if (c is True):
                            self._trace_msg(TRACE_LEVEL_INFO, AWR_CANCEL_MSG)
                            result = False
                            break
                if(storage == "SRAM" and result):
                    sendStatus = self._send_SRAM_file_close_command(storage)
                    if(sendStatus == False):
                        result = False
                elif(result):
                    self._send_file_close(storage)
                self._comm_close()
            else:
                self._trace_msg(TRACE_LEVEL_ERROR,"Failure while trying to connect...")
                result = False
            fSrc.close()
        else:
            self._trace_msg(TRACE_LEVEL_ERROR,"Invalid file size")
            result = False
        self._trace_msg(TRACE_LEVEL_DEBUG,"<-Exit download_file method")
        return result

    def erase_storage(self,storage="SFLASH",location_offset=0,capacity=0):
        self._trace_msg(TRACE_LEVEL_DEBUG, "->Entering erase_storage method")
        self._trace_msg(TRACE_LEVEL_ACTIVITY, str("-->Erasing storage [%s]" %(storage)))
        if (self._comm_open()):
            data = AWR_BOOTLDR_OPCODE_ERASE + Storages[storage] + \
                struct.pack(">I",location_offset) + struct.pack(">I",capacity)
            self._update_prog_msg("Sending Erase command to device...", 1)
            self._trace_msg(TRACE_LEVEL_ACTIVITY,"-->Sending Erase command to device...")
            self._send_packet(data)
            self._trace_msg(TRACE_LEVEL_DEBUG,"Erase command sent to device.")
            if (self._read_ack()):
                self._trace_msg(TRACE_LEVEL_DEBUG,"Erase storage ACK received.")
                self._trace_msg(TRACE_LEVEL_INFO,"-->Erase storage completed successfully!")

            else:
                self._trace_msg(TRACE_LEVEL_DEBUG,"Erase storage ACK not received.")
                self._trace_msg(TRACE_LEVEL_ERROR,"Erase storage did not complete. Reset device and try again")

        self._update_prog_msg("", 1)
        self._comm_close()
        self._trace_msg(TRACE_LEVEL_DEBUG,"<-Exiting erase_storage method")

    def download_file_6844(self,filename,file_offset,mirror_enabled,max_size,storage, imageProgList):
        self._trace_msg(TRACE_LEVEL_DEBUG, "->Entering download_file method")
        fSize = os.path.getsize(filename)
        result = True
        #Payload size is genralized to 8, previously 4 for SRAM and 1 for SFLASH
        self.cmdStatusSize = 8
        self._trace_msg(TRACE_LEVEL_ACTIVITY,"Downloading [%d] size [%d]"%(file_offset,fSize))
        if (fSize>0) and (fSize < MAX_FILE_SIZE):
            if (max_size < fSize):
                max_size = fSize
            try:
                fSrc = open(filename,"rb")
            except IOError:
                self._trace_msg(TRACE_LEVEL_FATAL, "Unable to open the file. Please double-check the name and path")
                return False
            if (self._comm_open()):
                self._update_prog_msg("Downloading [%d] size [%d]..."%(file_offset,fSize),1)
                if (self._send_start_download_6844(file_offset,fSize,max_size,mirror_enabled,storage)):
                    # counters to 0
                    offset = 0
                    spacingCnt = 0
                    # Get the counter limit values that determines spacing
                    # of update progress messages.
                    spacingCntLimit = imageProgList[0]
                    # Amount by which to increase percentage with each
                    # update_prog_msg call.
                    percentIncr = imageProgList[1]
                    while (offset < fSize):
                        buff = fSrc.read(self.chunksize)
                        bufflen = len(buff)
                        if (storage == "SRAM"):
                            sendStatus = self._send_chunkRAM(buff,bufflen)
                            if (sendStatus == False):
                                result = False
                                break
                        else:
                            sendStatus = self._send_chunk(buff,bufflen)
                            if (sendStatus == False):
                                result = False
                                break
                        spacingCnt += 1
                        if (spacingCnt == spacingCntLimit):
                            spacingCnt = 0
                            self._update_prog_msg("", percentIncr)
                        offset += bufflen
                        c = self._checkForCancel()
                        if (c is True):
                            self._trace_msg(TRACE_LEVEL_INFO, AWR_CANCEL_MSG)
                            result = False
                            break
                if(storage == "SRAM" and result):
                    sendStatus = self._send_SRAM_file_close_command_6844(storage)
                    if(sendStatus == False):
                        result = False
                elif(result):
                    self._send_file_close_6844(storage)
                self._comm_close()
            else:
                self._trace_msg(TRACE_LEVEL_ERROR,"Failure while trying to connect...")
                result = False
            fSrc.close()
        else:
            self._trace_msg(TRACE_LEVEL_ERROR,"Invalid file size")
            result = False
        self._trace_msg(TRACE_LEVEL_DEBUG,"<-Exit download_file method")
        return result

    def checkFileHeader(self, fileName, fileInfo):
        self._trace_msg(TRACE_LEVEL_DEBUG, "->Entering checkFileHeader method")
        self._trace_msg(TRACE_LEVEL_INFO, "Checking file %s for correct header for %s."%(fileName,self.partNum))
        # Check if file exists.
        fileExists = os.path.isfile(fileName)
        checkResult = True
        if (fileExists == True):
            fSize = os.path.getsize(fileName)
            if (fSize < FILE_HEADERSIZE):
                self._trace_msg(TRACE_LEVEL_ERROR, "File %s is too small: size = %d"%(fileName,fSize) + "!")
                checkResult = False
            else:
                # Try to open the file.
                try:
                    fSrc = open(fileName,"rb")
                except IOError:
                    self._trace_msg(TRACE_LEVEL_FATAL, "Unable to open the file. Please double-check the name and path")
                    checkResult=False
                if (checkResult == True):
                    #self.push_message(str("Flashing files to %d device."%(5)),FP_TRACE_LEVEL_INFO)
                    #self._trace_msg(TRACE_LEVEL_ACTIVITY, "RESULT TRUE")#debug

                    self._update_prog_msg("Checking fileType appropriateness for this device...", 2)
                    # Read first 4 bytes which should be the header
                    rawHeader = fSrc.read(FILE_HEADERSIZE)
                    if (sys.byteorder == 'little'):
                        header = struct.unpack("<L",rawHeader)[0]
                    else:
                        header = struct.unpack(">L",rawHeader)[0]
                    # ----------- temporary --------------
                    # for unit testing
                    #header = 0xB5500000
                    # ------------------------------------
                    # Create a masked header file since some AWR14xx files only have
                    # a 3-nibble header
                    # maskedHeader = header & 0xFFF00000
                    # Access valid file headers and types for the part number
                    fileHeaderList = self._getFileHeaderList()
                    #fileTypeList = self._getFileTypeList()
                    # Check if first 4 bytes match a possible header file for the
                    # partNumber.
                    if (header in fileHeaderList):

                        #self._trace_msg(TRACE_LEVEL_ACTIVITY, "RESULT TRUE2") #Result
                        # Add file Id to the fileInfo. For AWR16xx, use order field
                        # provided. For AWR14xx use location of header in header
                        # list to get file type.
                        # if ((self.partNum[1:5]==xWR16xx_PART_NUM) or (self.isDevicePG3OrLater())):
                        #     # Make sure that order number from UI is in the
                        #     # correct range. Should be 1,2,3, or 4 only
                        #     if (fileInfo.order <= 0 or fileInfo.order > 4):
                        #         checkResult = False
                        #         self._trace_msg(TRACE_LEVEL_ERROR, "Internal Error: File Order number value %d is not in valid range (1-4)"%(fileInfo.order))
                        #         self._trace_msg(TRACE_LEVEL_DEBUG,"<-Exit checkFileHeader method prematurely!!")
                        #         fSrc.close()
                        #         return checkResult
                        #     # File order should be between 0 and 3 for array indexing.
                        #     fileTypeIndex = fileInfo.order-1
                        # else: #xWR14xx/xWR12xx PG <= 2.0
                        #     fileTypeIndex = fileHeaderList.index(header)
                        # Make sure that order number from UI is in the
                        # correct range. Should be 1,2,3, or 4 only
                        if (fileInfo.order <= 0 or fileInfo.order > 4):
                            checkResult = False
                            self._trace_msg(TRACE_LEVEL_ERROR, "Internal Error: File Order number value %d is not in valid range (1-4)"%(fileInfo.order))
                            self._trace_msg(TRACE_LEVEL_DEBUG,"<-Exit checkFileHeader method prematurely!!")
                            fSrc.close()
                            return checkResult
                        # File order should be between 0 and 3 for array indexing.
                        #fileTypeIndex = fileInfo.order-1
                        self._trace_msg(TRACE_LEVEL_INFO, "%s device detected -> OK" %(self.partNum))
                        #fileInfo.file_id = fileTypeList[fileTypeIndex]
                        # Save the file size for later progress indicator calculations
                        fileInfo.fileSize = fSize
                        checkResult = True
                        self._update_prog_msg("", 1)
                    # elif ((self.partNum[0:5] in OlderFileFormatParts) and (maskedHeader in fileHeaderList) and (fileHeaderList.index(maskedHeader) < fileTypeList.index("CALIB_DATA"))):
                    #     fileTypeIndex = fileHeaderList.index(maskedHeader)
                    #     self._trace_msg(TRACE_LEVEL_INFO, "%s device, fileType=%s detected -> OK"%(self.partNum,fileTypeList[fileTypeIndex]))
                    #     fileInfo.file_id = fileTypeList[fileTypeIndex]
                    #     # Save the file size for later progress indicator calculations
                    #     fileInfo.fileSize = fSize
                    #     checkResult = True
                    #     self._update_prog_msg("", 1)
                    else:
                        self._trace_msg(TRACE_LEVEL_WARNING, "Header of %s file indicates it is not a valid file to flash to %s: "%(fileName,self.partNum) + hex(header))
                        checkResult = False
                    fSrc.close()
        else:
            self._trace_msg(TRACE_LEVEL_ERROR, "File %s does not exist!"%(fileName))
            checkResult = False
        self._trace_msg(TRACE_LEVEL_DEBUG,"<-Exit checkFileHeader method")
        return checkResult

    def calcProgressValues(self, images, fileSizeSum, formatOnDownload):
        self._trace_msg(TRACE_LEVEL_DEBUG, "->Entering calcProgressValues method")
        # Set the indicator range to UNIFLASH_PROG_INDICATOR_RANGE.
        indicatorRange = UNIFLASH_PROG_INDICATOR_RANGE
        if (formatOnDownload == True):
            # If flash should be erased before downloading files, this will
            # consume some of the progress bar range.
            indicatorRange = UNIFLASH_PROG_INDICATOR_RANGE - ERASE_PROG_VALUE
        # For each file, calculate the amount of progress bar that can
        # be allocated to it (based on file size and file size total).
        # After this, we can see how to display increments.
        for i in images:
            # Amount of progress bar that can be used for this file
            range = (i.fileSize*indicatorRange)/fileSizeSum
            # Number of chunks of data to be sent. For file download,
            # the progress bar is incremented based on number of chunks
            # to be sent.
            numChunksToSend = i.fileSize/DEFAULT_CHUNK_SIZE
            if (numChunksToSend < 1):
                numChunksToSend = 1
            if (range < 1):
                range = 1
            # If we have more chunks than range, then see how to distribute
            # increments over number of chunks. This is the spacing count.
            # Otherwise, split the progress bar range by the number of
            # chunks being sent.
            if (numChunksToSend > range):
                spacingCnt =  int(numChunksToSend/range)
                percentIncr = 1
            else:
                spacingCnt = 1
                percentIncr = int(range/numChunksToSend)
            # Save the spacing and increment values, using the image object
            # as the key.
            self.imageProgCntList[i] = [spacingCnt, percentIncr]
        self._trace_msg(TRACE_LEVEL_DEBUG,"<-Exit calcProgressValues method")

    def getImageProgCntList(self, image):
        # Return the image progress counter list of values:
        # spacing count and increment value.
        return self.imageProgCntList[image]

    def isPartNumSupported(self, partNum):
        #ex: partNum=AWRL6432==> AWRL64 in PartNumSupported
        return partNum[0:6] in PartNumSupported

    def get_prog_percentage(self):
        return self.progPercentage

    def update_prog_percentage(self, percentage):
        self.progPercentage = percentage

    def checkPropertiesMapKeys(self, propMap):
        keysPresent = True
        # check to make sure necessary fields are present in
        # propertiesMap dictionary
        if (COMPORT_KEY not in propMap):
            value = COMPORT_KEY
            keysPresent = False
        elif (MEMSELECT_KEY not in propMap):
            value = MEMSELECT_KEY
            keysPresent = False
        elif (PARTNUM_KEY not in propMap):
            value = PARTNUM_KEY
            keysPresent = False
        elif (DOWNLOADFORMAT_KEY not in propMap):
            value = DOWNLOADFORMAT_KEY
            keysPresent = False

        if (keysPresent is False):
            self._trace_msg(TRACE_LEVEL_FATAL, "Integration Error: \'%s\' key is not present in propertiesMap"%(value))
        return (keysPresent)

    # def determinePGVersion(self):
    #     self._trace_msg(TRACE_LEVEL_DEBUG, "->Entering determinePGVersion method")
    #     # ----- TEST ----
    #     serialStub.PARTNUM=self.partNum
    #     # ----- TEST ----
    #     # get the version from the device.
    #     versionRead = self.GetVersion()
    #     if (versionRead == ""):
    #         self._trace_msg(TRACE_LEVEL_DEBUG,"<-Exit determinePGVersion method, failure")
    #         return False
    #     if (versionRead in BootloaderVerPrePG3):
    #         # PG <= 2.0
    #         self.PG3OrLater = False

    #     else:
    #         # PG >= 3.0
    #         self.PG3OrLater = True
    #     self._trace_msg(TRACE_LEVEL_DEBUG,"<-Exit determinePGVersion method")
    #     return True
    # def determineSRVersion(self):
    #     self._trace_msg(TRACE_LEVEL_DEBUG, "->Entering determineSRVersion method")
    #     # ----- TEST ----
    #     serialStub.PARTNUM=self.partNum
    #     # ----- TEST ----
    #     # get the version from the device.
    #     versionRead = self.GetVersion()
    #     if (versionRead == ""):
    #         self._trace_msg(TRACE_LEVEL_DEBUG,"<-Exit determineSRVersion method, failure")
    #         return False
    #     if (versionRead in StatusResponseVerNew):
    #         # new status response version
    #         self.cmdStatusSize = 8

    #     else:
    #         # old Staus response version
    #         self.cmdStatusSize = 1
    #     self._trace_msg(TRACE_LEVEL_DEBUG,"<-Exit determineSRVersion method")
    #     return True
    # def isDevicePG3OrLater(self):
    #     return self.PG3OrLater
    
    #TODO: Address offset added
    def copyImagesList(self, images):
        filesList = []
        for i in images:
            fileObj = FilesObject(i.path, i.order)
            filesList.append(fileObj)
        return filesList

    # def addAutomaticDownload(self, filesList, path):
    #     if (self.PG3OrLater is False):
    #         # If this is the xWR14xx, then add the CONFIG file to
    #         # the file list.
    #         if (self.partNum[0:5] in CONFIGFileParts):
    #             numFiles = len(filesList)
    #             newAddition = FilesObject(path, numFiles)
    #             filesList.append(newAddition)
    #             self._trace_msg(TRACE_LEVEL_INFO, "note: CONFIG file is added to list of files for download to the device.")
    #             #for i in filesList:
    #             #    print i
    #             #    print i.path
    #             #    print i.order
    #             #    print i.file_id
    #     return

    def setPartNum(self, partNum):
        self.partNum = partNum
  
    def baudrate_switch(self,new_baudrate):
        self._trace_msg(TRACE_LEVEL_ACTIVITY,"new baudrate switch[%d]"%(new_baudrate))
        if (self._comm_open()):
            data = AR_BOOTLDR_OPCODE_SWITCH_BAUD + struct.pack(">I",new_baudrate)
            self._send_packet(data)
            status = self._read_ack()
            if status is True:
                self._trace_msg(TRACE_LEVEL_INFO,"Baudrate rate switched in device Ack Received")
                #self.com.baurate(new_baudrate) # Not required <---> New baud rate switching in Host        
                time.sleep(100/1000) #Host has to wait more than 5 msec, Here added 100 msec delay large
            else:
                self._trace_msg(TRACE_LEVEL_INFO,"Baudrate rate Not switched in device NAck Received")


        self._comm_close()
        self._trace_msg(TRACE_LEVEL_DEBUG,"exit baudrate switching")

        return status
    
    def get_flash_header_bytes(self, indexAdrressList):
        """
        Function to convert int to bytes and create meta header.
        :param restImageReservedBytes:
        :return:
        """
        byte_array = bytearray()

        self.bootIndex1 = int(indexAdrressList[0])
        self.bootIndex2 = int(indexAdrressList[1])
        self.bootIndex3 = int(indexAdrressList[2])
        self.bootIndex4 = int(indexAdrressList[3])
        self.bootIndex5 = int(indexAdrressList[0])
        self.bootIndex6 = int(indexAdrressList[1])
        self.bootIndex7 = int(indexAdrressList[2])
        self.bootIndex8 = int(indexAdrressList[3])

        byte_array.extend(self.flashHeaderMagWord.to_bytes(4, 'little'))
        byte_array.extend(self.bootImageLoadIndex.to_bytes(4, 'little'))
        byte_array.extend(self.bootIndex1.to_bytes(4, 'little'))
        byte_array.extend(self.bootIndex2.to_bytes(4, 'little'))
        byte_array.extend(self.bootIndex3.to_bytes(4, 'little'))
        byte_array.extend(self.bootIndex4.to_bytes(4, 'little'))
        byte_array.extend(self.bootIndex5.to_bytes(4, 'little'))
        byte_array.extend(self.bootIndex6.to_bytes(4, 'little'))
        byte_array.extend(self.bootIndex7.to_bytes(4, 'little'))
        byte_array.extend(self.bootIndex8.to_bytes(4, 'little'))
        byte_array.extend(self.Reserved5.to_bytes(20, 'little'))
        self.flashHeaderCRC32 = zlib.crc32(byte_array)
        byte_array.extend(self.flashHeaderCRC32.to_bytes(4, 'little'))

        byte_array.extend(self.flashHeaderFlashingPadding.to_bytes(8, 'little'))
        self.flashHeaderFlashingCRC32 = zlib.crc32(byte_array)
        byte_array.extend(self.flashHeaderFlashingReserved.to_bytes(4, 'little'))
        byte_array.extend(self.flashHeaderFlashingCRC32.to_bytes(4, 'little'))
        
        return byte_array
    
    def download_file_6844_barray(self, barray, offset_address,mirror_enabled,max_size,storage):
        fSize = len(barray)
        #print(fSize)
        #Status payload is 8
        self.cmdStatusSize = 8
        status = True
        #self._trace_msg(TRACE_LEVEL_ACTIVITY,"downloading size [%d]"%(fSize))
        if (fSize>0) and (fSize < MAX_FILE_SIZE):
            if (max_size < fSize):
                max_size = fSize

            if (self._comm_open()):
                if (self._send_start_download_6844(offset_address,fSize,max_size,mirror_enabled,storage)):
                    offset = 0
                    chunkCnt = 0
                    while (offset < fSize):
                        if  (offset + self.chunksize) < len(barray):
                            buff = barray[offset: offset+self.chunksize]
                        else:
                            buff = barray[offset:]
                        bufflen = len(buff)
                        if(storage == "SRAM"):
                            if (not self._send_chunkRAM(buff,bufflen)):
                                self._trace_msg(TRACE_LEVEL_ERROR,"NACK Received while Download")
                                status = False
                                break
                        else:
                            if (not self._send_chunk(buff,bufflen)):
                                self._trace_msg(TRACE_LEVEL_ERROR,"NACK Received while Download")
                                status = False
                                break
                        # print("Chunk ID: ", chunkCnt)
                        # print("chunk_time: ", chunk_time)
                        chunkCnt = chunkCnt + 1

                        offset += bufflen
                        #progress = int(40.0 * float(offset)/float(fSize))
                        #print ("[" + progress*"=" + ">" + (40 - progress)*" " + "]" + "\r",end="")
                if(storage   == "SRAM" and status):
                    status = self._send_SRAM_file_close_command_6844(storage)
                elif(status):
                    print("close command")
                    self._send_file_close_6844(storage)
                self._comm_close()
            else:
                self._trace_msg(TRACE_LEVEL_ERROR,"ERROR: Fail during connecting, File not Uploaded!")
                status = False
        else:
            self._trace_msg(TRACE_LEVEL_ERROR,"ERROR: Invalid file size")
            status = False
        self._trace_msg(TRACE_LEVEL_DEBUG,"exit download file")

        return status
    
    def debug_fix(self):
        #Only for issue fix data
        Image_data = [0x15, 0x02, 0x80, 0x61,0x30, 0x33, 0xFF, 0x0F]
        offset = 3859021824 # B
        Image_data_array = bytearray(Image_data)
        
        flashHeaderFlashingCRC32 = zlib.crc32(Image_data_array)
        flashHeaderFlashingReserved = 0 * 4
        Image_data_array.extend(flashHeaderFlashingReserved.to_bytes(4, 'little'))
        Image_data_array.extend(flashHeaderFlashingCRC32.to_bytes(4, 'little'))

        #print(Image_data)
        
        status = self.download_file_6844_barray(Image_data_array, offset, 0,0,'SFLASH')

        if(status == True):
            self._trace_msg(TRACE_LEVEL_ACTIVITY,"Timeout Increased")
        else:
            self._trace_msg(TRACE_LEVEL_ACTIVITY,"Timeout Increased command failed")

        return status

            




