# 3D Scanner project

The goal of this project is to create a 3d scanner using a 2d single-laser lidar, a cell phone camera, and a raspberry pi. Other sensors are in play as well, such as gps/imu and tof distance sensors. The idea is to have the scanning assembly on a gantry mounted to a section of 2040 extrustion with a fine pitch lead screw and a stepper motor to move the assembly up and down. The raspberry pi will raise and lower the scanning array while recording the data and once the scan is complete it will re-construct the scanned item as a point cloud.

* POC Goals: be able to construct a point cloud of the object being scanned. nothing complicated, just get something working that outputs a recognizable point cloud

* Extended goals: 

    * GPS/INU integration 
        * Doing larger outdoor scans would be of great interest to me and localizing them with gps should be fairly trivial, assuming I can get some data worth using out of a $9 gps chip off amazon. Long term I'd like to have an rtk base station at my house with a publicly hosted feed of the corrective data but that's a $1000 investment before considering time involved.
        * Imu integration would also be of great interest to me, having the ability to articulate the lidar to get multiple scans from different angles would yeild a more accurate 3d model
    
    * TOF distance sensor integtation
        * Thought it might be nice to use a laser distance sensor to calculate the height of the scanning array, we'll see how that works out


## Bill of Materials

1. Raspberry pi 5, nvme hat, active cooler
2. RPLidar A1M8
3. GT-U7 GPS
4. 32db gps antenna
5. BerryIMUv3
6. vlx...
7. USB to Serial adapters
8. USB Hub

## Links and References

## PI Setup and Configuration

1. Installed raspbian desktop 64 bit through the built in web installer
2. Update sources and packages
    * ```bash
      sudo apt-get update
      sudo apt-get upgrade
      ```
3. Create python virtual environment
    * ```bash
      python3 -m venv /path/to/virtual/environment
      ```
4. Update bashrc to alias python to your new virtual environment
    * ```bash
      # At the time of this project, python3.11 is packaged with raspbian, you should check the bin folder in your virtual environment and alias the version that you have
      alias python=/path/to/virtual/environment/bin/python
      alias python3=/path/to/virtual/environment/bin/python3
      alias python3.11=/path/to/virtual/environment/bin/python3.11
      alias pip=/path/to/virtual/environment/bin/pip
      alias pip3=/path/to/virtual/environment/bin/pip3
      alias pip3.11=/path/to/virtual/environment/bin/pip3.11
      ```
5. Establish persistent mounts for USB devices via fstab
    * Establish existing usb device name by running `dmesg | grep tty`
    * Run `sudo lsusb -v | grep 'idVendor\|idProduct\|iSerial'` to get a list of attributes for usb devices
        * My results:
          ```
          daniel@3d-scanner:~ $ sudo lsusb -v | grep 'idVendor\|idProduct\|iSerial'
          idVendor           0x1d6b Linux Foundation
          idProduct          0x0003 3.0 root hub
          iSerial                 1 xhci-hcd.1
          idVendor           0x0403 Future Technology Devices International, Ltd
          idProduct          0x6001 FT232 Serial (UART) IC
          iSerial                 3 B003202X
          idVendor           0x0403 Future Technology Devices International, Ltd
          idProduct          0x6001 FT232 Serial (UART) IC
          iSerial                 3 B00322UQ
          idVendor           0x10c4 Silicon Labs
          idProduct          0xea60 CP210x UART Bridge
          iSerial                 3 0001
          idVendor           0x0403 Future Technology Devices International, Ltd
          idProduct          0x6001 FT232 Serial (UART) IC
          iSerial                 3 B003206Q
          idVendor           0x1a40 Terminus Technology Inc.
          idProduct          0x0101 Hub
          iSerial                 0 
          idVendor           0x046d Logitech, Inc.
          idProduct          0xc53f 
          iSerial                 0 
          idVendor           0x1d6b Linux Foundation
          idProduct          0x0002 2.0 root hub
          iSerial                 1 xhci-hcd.1
          idVendor           0x1d6b Linux Foundation
          idProduct          0x0003 3.0 root hub
          iSerial                 1 xhci-hcd.0
          idVendor           0x258a 
          idProduct          0x0148 
          iSerial                 0 
          idVendor           0x1d6b Linux Foundation
          idProduct          0x0002 2.0 root hub
          iSerial                 1 xhci-hcd.0

          ```
    * Run `sudo nano /etc/udev/rules.d/99-usb-serial.rules` and add entries for each of your devices
        * My 99-usb-serial.rules:
          ```
          SUBSYSTEM=="tty", ATTRS{idVendor}=="10c4", ATTRS{idProduct}=="ea60", ATTRS{serial}=="0001", SYMLINK+="rplidara1m8"
          SUBSYSTEM=="tty", ATTRS{idVendor}=="0403", ATTRS{idProduct}=="6001", ATTRS{serial}=="B003202X", SYMLINK+="serial1"
          SUBSYSTEM=="tty", ATTRS{idVendor}=="0403", ATTRS{idProduct}=="6001", ATTRS{serial}=="B00322UQ", SYMLINK+="serial2"
          SUBSYSTEM=="tty", ATTRS{idVendor}=="0403", ATTRS{idProduct}=="6001", ATTRS{serial}=="B003206Q", SYMLINK+="serial3"
          ```