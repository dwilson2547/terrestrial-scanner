from datetime import datetime
import bz2
from multiprocessing import Process

class BufferedLogger:

    split_bytes = 102400000
    buffer: bytearray = bytearray()
    buffer_len = 0
    counter = 0

    def add_measure(self, measure):
        new_str = f'{measure[0]}, {measure[1]}, {measure[2]}, {measure[3]}, {datetime.now().timestamp()}|'
        self.add_to_buffer(self.encode(new_str))
        self.split_check()
        
    def encode(self, val: str):
        return val.encode('utf-8')
    
    def add_to_buffer(self, val: bytes):
        self.buffer.extend(val)
        self.buffer_len += len(val)

    def split_check(self):
        if self.buffer_len > self.split_bytes:
            self.split()
    
    def split(self):
        # with open(f'./lidar_output_{self.counter}.bin', 'wb') as f:
        #     f.write(self.buffer)
        temp = self.buffer
        self.buffer = bytearray()
        self.buffer_len = 0
        self.counter += 1
        p = Process(target=self.write_file, args=(temp, self.counter - 1))
        p.start()
        

    def write_file(self, data, counter):
        with bz2.open(f'./lidar_output_{counter}.bz2', 'wb') as f:
            f.write(data)


    def stop(self):
        self.split()
