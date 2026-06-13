#!/usr/bin/env python3

import argparse
from datetime import datetime
from os import path

from buffered_logger import BufferedLogger

from rplidar import RPLidar

import logging
from logging.handlers import RotatingFileHandler
logging.basicConfig(
        handlers=[RotatingFileHandler('./my_log.log', maxBytes=10000000, backupCount=10)],
        level=logging.WARNING,
        format="[%(asctime)s] %(levelname)s [%(name)s.%(funcName)s:%(lineno)d] %(message)s",
        datefmt='%Y-%m-%dT%H:%M:%S')


logger = logging.getLogger()
logger.setLevel(logging.WARNING)

BAUDRATE: int = 115200
TIMEOUT: int = 1

bl = BufferedLogger()


def run():
    description = 'rplidar measurement'
    epilog = 'The author assumes no liability for any damage caused by use.'
    parser = argparse.ArgumentParser(prog='./device_measurement.py', description=description, epilog=epilog)
    parser.add_argument('device', help="device path", type=str)
    parser.add_argument("--raw", help="Show only measurement data", action="store_true")
    args = parser.parse_args()
    dev_path = args.device
    if args.raw:
        raw = True
    else:
        raw = False

    if path.exists(dev_path):
        lidar = RPLidar(port=dev_path, baudrate=BAUDRATE, timeout=TIMEOUT)
        try:
            if not raw:
                print('Print measurements - Press Crl+C to stop.')
                now = datetime.now()
                date_time = now.strftime("%d/%m/%Y %H:%M:%S")
                print('Date & Time  : {0}'.format(date_time))
            for val in lidar.iter_measures():
                # bl.add_measure(val)
                log = f'{val[0]}, {val[1]}, {val[2]}, {val[3]}'
                # print(log)
        except KeyboardInterrupt:
            lidar.stop()
            lidar.stop_motor()
            lidar.disconnect()
            bl.stop()
    else:
        print('[Error] Could not found device: {0}'.format(dev_path))


if __name__ == '__main__':
    run()
