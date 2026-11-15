import socket
import math
import json


client = socket.socket()
address = ('127.0.0.1', 5000)

client.connect(address)
print("Connected...")

for i in range(3):
    # Отправляем запрос на получение одного значения
    client.send(b'satellites')

    # data - массив словарей
    data = client.recv(65536)
    # print(data.decode())

client.close()

data = json.loads(data.decode())
satellites_data = []
for satellite in data:
    sat = {}
    sat['r'] = math.sqrt(
        float(satellite['x'])**2 + 
        float(satellite['y'])**2 + 
        float(satellite['z'])**2)
    
    sat['v'] = math.sqrt(
        float(satellite['Vx'])**2 + 
        float(satellite['Vy'])**2 + 
        float(satellite['Vz'])**2)
    
    sat['R'] = satellite['R']

    satellites_data.append(sat)
print(satellites_data[0])