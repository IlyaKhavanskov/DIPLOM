# log.info(f"{request.remote_addr} | {user.x} | {user.y} |{user.z} | {x_pr} | {y_pr} | {z_pr} | {dx} | {dy} | {dz}")
import user_class as us
import matplotlib.pyplot as plt
import statistics
import numpy as np

error_x = []
error_y = []
error_z = []

raw_geoposition = {
        'x': [],
        'y': [],
        'z': []
}

geodez_geoposition = {
        'x': [],
        'y': [],
        'z': []    
}

error_vector = {
        'dx': [],
        'dy': [],
        'dz': [] 
}

user_ip = set()
user_dict = {}

with open('user_data.log','r', encoding='utf-8' ) as file:
    for line in file:
        
        columns = line.strip().split('|') # список строк

        # for colomn in columns:
            # print(colomn)


            
            
        if columns[1] not in user_ip :
            user_ip.add(columns[1])
            user = us.User() # создаем пользователя
            user.ip = columns[1]
            user_dict[columns[1]  
                    #   ip пользователя
                    ] = user # сам пользователь

            setattr(user,
                    'raw_geoposition' , 
                        {
                            'x': [columns[2]],
                            'y': [columns[3]],
                            'z': [columns[4]]
                        }
                    )

            setattr(user,
                        'geodez_geoposition' , 
                            {
                                'x': [columns[5]],
                                'y': [columns[6]],
                                'z': [columns[7]]
                            }
                    )

            setattr(user,
                    'error_vector' , 
                        {
                            'dx': [columns[8]],
                            'dy': [columns[9]],
                            'dz': [columns[10]]
                        }
                    )
            # print(columns[1])
        else:
            # columns[1] - это ip
            user = user_dict[columns[1]]

            user.raw_geoposition['x'].append(columns[2])
            user.raw_geoposition['y'].append(columns[3])
            user.raw_geoposition['z'].append(columns[4])

            user.geodez_geoposition['x'].append(columns[5])
            user.geodez_geoposition['y'].append(columns[6])
            user.geodez_geoposition['z'].append(columns[7])

            user.error_vector['dx'].append(columns[8])
            user.error_vector['dy'].append(columns[9])
            user.error_vector['dz'].append(columns[10])


if not user_ip:
    raise SystemExit("В user_data.log нет записей: сначала выполните обмен с сервером")

# print(*user_ip)
first_user = next(iter(user_ip))
print(first_user)

raw_x = np.array(user_dict[first_user].raw_geoposition['x'], dtype=float )
pr_x = np.array(user_dict[first_user].geodez_geoposition['x'], dtype=float )
d_x = np.array(user_dict[first_user].error_vector['dx'], dtype=float )

raw_y = np.array(user.raw_geoposition['y'], dtype=float)
pr_y = np.array(user.geodez_geoposition['y'], dtype=float)
d_y = np.array(user_dict[first_user].error_vector['dy'], dtype=float )
    
raw_z = np.array(user.raw_geoposition['z'], dtype=float)
pr_z = np.array(user.geodez_geoposition['z'], dtype=float)
d_z = np.array(user_dict[first_user].error_vector['dz'], dtype=float )

print(f'количество пользователей {len(user_ip)} \n')

if len(raw_x) == len(pr_x) and len(raw_x) > 0:
        print(f"\n Средние абсолютные ошибки до коррекции:")

        err_x = np.abs(raw_x - pr_x)
        err_y = np.abs(raw_y - pr_y)
        err_z = np.abs(raw_z - pr_z)

        print(f"   X: {np.mean(err_x):.4f}")
        print(f"   Y: {np.mean(err_y):.4f}")
        print(f"   Z: {np.mean(err_z):.4f}")

        
        err_x = np.abs((raw_x - d_x) - pr_x)
        err_y = np.abs((raw_y - d_y) - pr_y)
        err_z = np.abs((raw_z - d_z) - pr_z)

        print(f"\n Средние абсолютные ошибки после коррекции:")
        print(f"   X: {np.mean(err_x):.4f}")
        print(f"   Y: {np.mean(err_y):.4f}")
        print(f"   Z: {np.mean(err_z):.4f}")

        err_3d_before = np.sqrt((raw_x - pr_x)**2 +
                                (raw_y - pr_y)**2 +
                                (raw_z - pr_z)**2)
        err_3d_after = np.sqrt(((raw_x - d_x) - pr_x)**2 +
                               ((raw_y - d_y) - pr_y)**2 +
                               ((raw_z - d_z) - pr_z)**2)
        print(f"\nСредняя 3D-ошибка до коррекции: {np.mean(err_3d_before):.4f} м")
        print(f"Средняя 3D-ошибка после коррекции: {np.mean(err_3d_after):.4f} м")

        
        # print(f"\n Среднеквадратичные отклонения (RMS):")
        # print(f"   X: {np.sqrt(np.mean(err_x**2)):.4f}")
        # print(f"   Y: {np.sqrt(np.mean(err_y**2)):.4f}")
        # print(f"   Z: {np.sqrt(np.mean(err_z**2)):.4f}")




fig1 = plt.figure(figsize = (7,4))
ax = fig1.add_subplot(projection='3d')
ax.scatter(raw_x, raw_y, raw_z, c='red', marker='.', label='Сырые координаты')
ax.scatter(pr_x, pr_y, pr_z, c='green', marker='o', label='Истинные координаты')

x_corrected = raw_x - d_x
y_corrected = raw_y - d_y
z_corrected = raw_z - d_z

ax.scatter(x_corrected, y_corrected, z_corrected, c='blue', marker='+', label='Скорректированные координаты')

ax.set_xlim(raw_x.min() - 10, raw_x.max() + 10)
ax.set_ylim(raw_y.min() - 10, raw_y.max() + 10)
ax.set_zlim(raw_z.min() - 10, raw_z.max() + 10)

ax.set_xlabel('Координата X (м)', fontsize=11, labelpad=10)
ax.set_ylabel('Координата Y (м)', fontsize=11, labelpad=10)
ax.set_zlabel('Координата Z (м)', fontsize=11, labelpad=10)
ax.legend()

plt.show()
