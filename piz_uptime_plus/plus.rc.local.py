#!/usr/bin/env python
# -*- coding: utf-8 -*-

######################################################################
# (C) GP Consilting Inc for ALCHEMY POWER INC 2021 - ALL RIGHT RESERVED.
# CODE SUBJECT TO CHANGE AT ANY TIME.
# YOU CAN COPY/DISTRIBUTE THE CODE AS NEEDED AS LONG AS YOU MAINTAIN
# THE HEADERS (THIS PORTION) OF THE TEXT IN THE FILE.
######################################################################
# Last update 11/23/2021
# Added Battery Dont care situation i.e. irrespective of battery voltage setting, trigger power off when shutdown is initiated. 
#
# NOTE - temperature measurement is + or - 2 C
#
# If you are running this script in the background, you may not need to capture all the data. You can comment out the print statements.
# Save a copy of this code if you comment out the print statements as you may need to run this interactively to see operating conditions. 
#
#

import time
import smbus
import sys
assert ('linux' in sys.platform), "This code runs on Linux only."
import os
import signal
import subprocess

from smbus import SMBus
from sys import exit

# for older PI's (version 1) use bus = SMBus(0) in statement below.
bus = SMBus(1)
#=========================================================================================================
# DO NOT CHANGE THE VALUES OF VARIABLES IN UPPER CASE
#=========================================================================================================
# Default address of the unit.
DEFAULT_ADDRESS = 0x32
# Max # seconds the unit can wait
MAX_TIMER = 480 # Maximum time to wait via UPS function before power is cut-off
# MAX_TIMER is the maximum time needed to shutdown. Time is in seconds (400 seconds or 6 minutes, 40 seconds.
# Processor can handle 65535 seconds or 1092 minutes or 18 hours. Change that as needed for your application. 
#
MAX_TO = 255 # Maximum time out value to wait once power comes back on.
# The Time out is for those situations where the power can come on and go off intermittantly after an power
# outage. Every time the power comes on, the processor counts down. If the power fails, the count down timer
# resets it self and starts counting down again. 
# Note for the duration the power is on, the battery will be charged. Power to the Pi is not sent unless
# the power remains on for the duration specified.
# Maximum time out duration wait time is 4.25 minutes.
#
#=========================================================================================================
#
# Read all variables as one block. Block is 31 bytes.
#=========================================================================================================
# lange = number of bytes to read fro I2C command
lange = 31 # number of bytes to read in the I2C block. 
#=========================================================================================================
#
# address is the I2C address of the onboard processor.
# Use i2cdetect -y 1 to find the address. Use "y 0" for older Pi's.
address = 0x32
new_address_set = 0
# Change address if needed. Has to be even due to 7 bit addressing.
# Default battery level when shutdown is triggered
#=========================================================================================================
# Check address, change if needed - USE WITH CARE AND PROPER TESTING.
#=========================================================================================================

if (address != DEFAULT_ADDRESS):
	try:
		bus.write_quick(DEFAULT_ADDRESS)
		new_address_set = 1
	except IOError:
            pass
	if (new_address_set):
		bus.write_i2c_block_data(default_address, 0x00, [0x05, address]) 	# Default address is 32. Change the default to the new address
	else: # Write the address anyway.
		bus.write_i2c_block_data(address, 0x00, [0x05, address]) 	# Default address is 32. Change the default to the new address
		time.sleep(5) # wait 5 seconds for I2C to recover
# Debug
#	reading  = bus.read_i2c_block_data(address, 0x00, lange) # Read back lange bytes.
#	print reading
#
#=========================================================================================================
#
# Battery V
#=========================================================================================================
# Note V_batt_min is the minimum battery V at which the shutdown is triggered.
V_batt_min = 34 # Minimum V of battery below which shutdown is triggered. Note 3.1V is written as 31 (i.e. V * 10)
if (V_batt_min < 29):
# 	print("Battery value is too low. Please make it 29 or higher.")
# 	print("Li-Ion batteries will not have enough power to shutdown properly.")
	exit(1)
#=========================================================================================================
#
# Timer Value 
#
# This tells the processor to keep the UPS on for "timer" seconds before turning power off.
# Maximum timer allowed is 400 seconds or appx 6 min, 36 seconds.
#=========================================================================================================
# Defined above MAX_TIMER = 480
timer = 60 # Default timer value is 30 seconds. 
#
#=========================================================================================================
#
# Battery dont care or Battery_dont_care variable is used to power off the pi when 
# 	- Power is fails or power is turned off. 
# Ideal for Pi's in an automobile or other locations where power can go on/off frequently.
# The system provides UPS power for "timer" seconds till shutdown completes. After "timer" seconds, power is
# turned off.
#=========================================================================================================
Battery_dont_care = 1 # Default is 0 i.e. run the battery as a UPS till battery runs low, then power off.
		      # If value is set to 1, the shutdown sequence begins when power failure is detected. 
#=========================================================================================================
#
# Parse the timer values as a high byte and low byte for the processor. As discussed above, timer value
# can be 65535. The max value is set above using MAX_TIMER.
#=========================================================================================================
timer_high = ((timer & 0xFF00)>>8)
timer_low  = ((timer & 0x00FF ))
# Debug
# print ("Timer High is ", timer_high)
# print ("Timer low is ", timer_low)
if ((timer > MAX_TIMER) or (timer < 10) ):
#	print ("Max timer exceeded minimum or maximum value for shutdown. More than 400 seconds is not supported.")
	exit(2)

#=========================================================================================================
#
# Power on Time Out (or wait) time.
#
# This is the Time out or time to wait after power returns.
# This is used to eleminate power-yo-yo situations.
# Every time power is on and goes off, the value is reset.
# So for example, if the system should wait say 30 seconds, power fails again in 25 seconds while waiting
# the system wait time clock is reset back to 30 seconds, i.e. the system will wait 55 seconds in this 
# situation.
# Max value is 255 seconds or appx 4 min, 30 seconds.
#=========================================================================================================
Power_on_TO =  0 # A value of zero implies - Dont wait - turn on power to the Pi after power comes on. 
		 # A value greater than 0 causes the system to wait for that
		 # many seconds to see if the power has stabilized when it comes back.
		 # This value is used to pervent Power on yo-yo situation
		 # after power returns. 
		 # Note 1: This may not be as useful if 
		 # PLUS board is used as a UPS and power goes off after battery
		 # runs low. When the batter is low, there is not enough power to wait.
		 # so system remains off till the battery charges up enough.
		 # Note 2: The battery starts charging while the system waits for
		 # power to stabilize.
		 # Note 3: During the "wait" for power to stabilize - the blue LED blinks on for
		 # for 2 seconds and off for 2 seconds i.e. 4 second on-off cycle.
if((Power_on_TO > MAX_TO) or (Power_on_TO < 0)):
#	print("Max time exceed minimum or maximum value.")
	exit(1)
#=========================================================================================================
shutdown_start = 0 # This variable shows shutdown has started. 0 = no shutdown. 1 = shutdown started. 
#=========================================================================================================
# The data to-from I2C is defined below.
#=========================================================================================================
#  The byte offsets define how the values are sent by I2C as a block. Pick the right set of bytes.
#  00 or 0x00 -> Wake up (not used in this version of the code).
#  01 or 0x01 -> Shutdown has started - 0 = no, 1 = yes
#  02 or 0x02 -> Time out timer, high byte
#  03 or 0x03 -> Time out timer, low byte
#  04 or 0x04 -> Low Battery value. Default is 3.1 V (Sent as integer e.g. 31 - take the value needed and multiply by 10. Once decimal place only.)
#  05 or 0x05 -> Change I2C address - recommended not to be used for now.
#  06 or 0x06 -> Battery dont care situation i.e. power off after timeout seconds, irrespective of battery level. Ideal for automobiles or frequent on/off 
#                situations.
#  07 or 0x07 Power On Time Out - wait for max 255 seconds before power is turned on.
#  08 or 0x08 to 09 or 0x09 -> FUTURE USE.
#  10 or 0x0A -> Vin High Byte, result in mV.
#  11 or 0x0B -> Vin Low Byte, result in mV.
#  12 or 0x0C -> Vbattery High Byte, result in mV.
#  13 or 0x0D -> Vbattery Low Byte, result in mV.
#  14 or 0x0E -> Vout High Byte, result in mV.
#  15 or 0x0F -> Vout Low Byte, result in mV.
#  16 or 0x10 -> V NTC High Byte, result in mV.
#  17 or 0x11 -> V NTC Low Byte, result in mV.
#  18 or 0x12 -> Battery current, measured as V, High Byte, result in mV.
#  19 or 0x13 -> Battery current, measured as V, Low  Byte, result in mV.
#  20 or 0x14 -> Input current, across 20mOhm resistor, High Byte, result in mV. Input current is when Power is on. Measures current used by Pi and battery charging.
#  21 or 0x15 -> System current, across 20mOhm resistor, Low Byte, result in mV.
#  22 or 0x16 to 31 or 0x1F -> FUTURE USE
#  Only values from 0-9 can be written, other values are read only.
#  All right justified.
#=========================================================================================================
#
#
# Now we determine the operating parameters.
# zeit (German for time) - tells how frequently you want the readings to be read from the ADC. Define the
# time to sleep between the readings.
#
# All the timeouts and other operational variables.
zeit = 30 # Sleep zeit seconds between reading.
#
#
#=========================================================================================================
#
# Min Input Voltage from USB
# Below this input V value, we start monitoring for power failure or shut down system if needed.
# NOTE: if a bad power supply is used where input V drops on a heavy load, the system may go through an
#       endless reboot cycle. Recommend using a power adapter 15W or more. Anker USB-C power adapters 
#       have been used during the test cycle and work very well. Available on Amazon.
#=========================================================================================================
V_in_min = 4.6 # Minimum input Voltage. Below this voltage level, it is not recommended to operate the Pi.
#
#=========================================================================================================
#
# Error compensation 
#=========================================================================================================
err = 0.000 # Compensate for error. Components are 1% most cases, and may need compensation.
#=========================================================================================================
#
# Battery charging temperature range.
# Temperature values below in degrees Celsius (C).
# Temperature is monitored for battery charging. Temperature is measured on the under side of 
# Pi-UpTime, Pi-Z-UpTime and the Pi-Z-UpTime PLUS boards.
#
# Temp min/max is the min and max temperature for which battery can charge.
# This can be changed to suite your needs. Recommend you read battery manufactures specifications before
# changign the values below.
#=========================================================================================================

Temp_min = 0.0 # Min temperature at which battery charging can begin
Temp_max = 50.0 # Max temperature after which battery charging should be discontinued.
                # Best to provide cooling e.g. a fan or heating element for colder climates.
# This range is conservative. Change as recommended by battery manufacturer.

#####################################################################################################################
# Define the keyboard interrupt routine.
def keyboardInterruptHandler(signal, frame):
#	print
#	print("KeyboardInterrupt (ID: {}) detected. Cleaning up...".format(signal))
	sys.stdout.flush()	
	exit(0)
#####################################################################################################################

#=========================================================================================================
#
# Start watching for Keyboard interrupt
#=========================================================================================================
signal.signal(signal.SIGINT, keyboardInterruptHandler)

#=========================================================================================================
#
# Once the operating parameters are defined above, make sure these values are passed on to micro-contoller.
# Note - make sure if you changed the I2C address, the address variable above is set properly as well.
# Lets get started......
#=========================================================================================================
bus.write_i2c_block_data(address, 0x00, [0x00, shutdown_start, timer_high, timer_low, V_batt_min, address, Battery_dont_care, Power_on_TO])

#=========================================================================================================
#
# Main routine. 
#=========================================================================================================

#
#print ("Date & Time               Vin    Vout   Batt     Board Temp.    Ibatt   Iin")
#print ("                                        V        C      F        mA      mA")
while (True):
	reading  = bus.read_i2c_block_data(address, 0x00, lange) # Read back lange bytes as a block
	time.sleep(1)
#Debug - print the data read
#	print ("I2C bytes received is ", reading)
	# Result in V, convert from mV to V and compensate for any error (defined earlier)
	Vin = ((( ((reading[0x0A] & 0xFF  ))<<8) ) + (reading[0x0B] & 0xFF  )) / 1000.0 - err
	Vbattery = ((( ((reading[0x0C] ))<<8)) + (reading[0x0D] & 0x0F )) / 1000.0 - err
	Vout = ((( ((reading[0x0E] ))<<8)) + (reading[0x0F] & 0xFF )) / 1000.0 - err
	TempV = ((( ((reading[16]))<<8)) + (reading[17] & 0xFF)) / 1000.0 - err
	Ibattery = ((( ((reading[18]))<<8)) + (reading[19] & 0xFF)) - err # reading in mA as we did not convert V
	if (Vin > V_in_min):  # Battery is charging  # See page 31 of data sheet
		Ibattery = (Ibattery / 0.36) 
	else: # battery is discharging
		Ibattery = (Ibattery / 0.40)
	Iin = ((( ((reading[20]))<<8)) + (reading[21] & 0x0F)) / 0.02 # V across 20 mOhm, current in mA

#
	TempC = (4.236 - TempV) / 0.06300 # Temperature in C calculated.
	TempF = TempC * 1.8 + 32.0  # Temperature in F
# Temperature is measured by measuring the V across the NTC. We assume a linear behavior in the use range.
# According to Murata data sheet, the measurement of temperature is determined as below.
#	R = R_ambient * exp (B) (1/T - 1/Tambient)
#	R_ambient = 10K
#	T_ambient = 25 C (need this in kelvin) = 298.15 K
#	We can avoid complexity in calculation by assuming linearity.
#   Doing some measurements and calculations
#  Depending on Thermister in use, 
#  Temperature = -0.00812 * Temp_V + 9.164
#   Temperature = -0.0408 * Temp_V + 4.0
#     where Temp_V is the Voltage measured by ADC
#   Temperature is in degrees C.


#=========================================================================================================
#
# Print values calculated so far.
#=========================================================================================================
#	if (Vin > V_in_min):
#		print ("%s %6.3f %6.3f %6.3f %7.1f %6.1f %8.2f %8.2f" % (time.ctime(), Vin, Vout, Vbattery, TempC, TempF, Ibattery, Iin)) 
#	else:
#		Iin = 0 # Get rid of spurious Iin values.
#		print ("%s %6.3f %6.3f %6.3f %7.1f %6.1f %8.2f %8.2f" % (time.ctime(), Vin, Vout, Vbattery, TempC, TempF, Ibattery, Iin)) 

#=========================================================================================================
#
# Check to see if we need to initiate a shutdown. If we do, we have to tell the
# microcontroller shutdown has initiated. If shutdown is not needed, reset the 
# shutdown variable and inform the microcontroller shutdown was aborted.
#=========================================================================================================
        # If input V is low and battery V is low initiate the shutdown process.
	if ( Vin < V_in_min ): # Vin has failed or is a brownout
		if ((Vbattery*10 < V_batt_min ) or (Battery_dont_care) or (shutdown_start == 1)): # Battery is low, time to shutdown. Note Vbattery is specified above as Voltage * 10

#			print("Shutdown initiated at %s " % (time.ctime()))
			shutdown_start = 1  # Inform microcontroller shutdown has started.
			bus.write_i2c_block_data(address, 0x00, [0x00, shutdown_start, timer_high, timer_low, V_batt_min, address, Battery_dont_care, Power_on_TO])
#Debug - Make sure the shutdown value has been written.
#			reading  = bus.read_i2c_block_data(address, 0x00, lange) # Read back lange bytes as a block
			shutdown_start = reading[0x01] # Check if the processor detected the battery has run low.
			if (shutdown_start == 0):
				pass # we do nothing as in the next iteration we initate a shutdown.
				     # Processor may initiate a shut down as it may detect a low battery. In this case we better shuydown the Pi as well.
#			print ("I2C bytes received is ", reading)
#			sys.stdout.flush()
#Debug complete.
			time.sleep(1) # wait for a second 
                        #
                        # The command shuts down the pi right away (i.e. 0 minutes.) 
			#
                        # The subprocess method forks a process which can run in the background while this
                        # program exits properly. os.system method continues to run in the program thread.
                        #
#			print ("At %s, Vin = %4.2f, Vout = %4.2f, Vbattery = %4.2f, Temperature = %5.2fC %5.2fF" % (time.ctime(), Vin, Vout, Vbattery, TempC,TempF)) 
			# Print the values see operating parameters at the instant shutdown is triggered.
                        # Flush any stdout messages before exiting..
			sys.stdout.flush()
			subprocess.call("shutdown -h now &", shell=True)
                        #
                        # Sleep for a fraction of a second or so for the shutdown process to fork and then exit
                        # Print the values out if needed - ok for debug.
			time.sleep(0.5)
			exit() # Exit out of the code - no further print etc. is printed.
                #
                # Note the if statement falls out of the code if all is well.
                #
#=========================================================================================================
#
# You can comment out the temperature monitoring if you desire. The hardware will ensure temperature is in 
# the operating range.
# Lets monitor temperature on the board.
#=========================================================================================================
#	if(Vin > V_in_min): # Vin is on - so temperature is critical for charging
#		if (TempC < Temp_min): # Temperature is too cold
#			print ("Temperature is too cold for battery charging - at %s, Temperature is  %5.2f" % (time.ctime(), TempC))
#	if(Vin > V_in_min): # Vin is on - so temperature is critical for charging
#		if (TempC > Temp_max): # Temperature is too hot
#			print ("Temperature is too hot for battery charging -  at %s, Temperature is  %5.2f" % (time.ctime(), TempC))
#        # You can modify the code to page you or send you an email if the temperature gets too hot. 
#	 # Note - the temperature measured is near the BCM and NOT CLOSE TO THE BATTERY. So please compensate for that, based on your environment.

#=========================================================================================================
# Loop after sleeping zeit seconds.
#=========================================================================================================
	sys.stdout.flush()
	time.sleep(zeit)
