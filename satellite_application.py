import socket, json, asyncio
import parse_ionix as p_ion
import redis
import lib
import numpy as np

host, port = '127.0.0.1', 5000
r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((host, port))
server.listen()
print("Server starts")

con, addr = server.accept()
print("client:", addr)

import traceback

while True:
    raw = con.recv(1024)
    if not raw:
        print("Клиент отключился")
        break
    client_msg = raw.decode().strip()

    try:
        if client_msg == 'satellites':
            satellites = asyncio.run(lib.get_sats())

            for satellite in satellites:

            
                # Не изменяем исходные x/y/z и tb
                state, ax, ay, az = lib.satellite_position(satellite, t_offset=500)

                satellite.update({
                    "x_calc": float(state[0]),
                    "y_calc": float(state[1]),
                    "z_calc": float(state[2]),
                    "Vx_calc": float(state[3]),
                    "Vy_calc": float(state[4]),
                    "Vz_calc": float(state[5]),
                    "ax_calc": float(ax),
                    "ay_calc": float(ay),
                    "az_calc": float(az),
                })

                r.hset(satellite["R"], mapping=satellite)

            con.sendall(json.dumps(satellites, default=float).encode())

        elif client_msg == 'stop':
            break
        else:
            con.sendall(b'unknown command')

    except Exception as e:
        traceback.print_exc()
        # Обязательно ответить клиенту, чтобы он не ждал
        con.sendall(json.dumps({"error": str(e)}).encode())