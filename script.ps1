
#!/usr/bin/env pwsh

# Запуск по очереди с паузой в 2 секунды между ними
start powershell "-NoExit -Command python -i ionix_application.py";       
start powershell "-NoExit -Command python -i ServerNew.py";       
start powershell "-NoExit -Command python -i ServerNew2.py";     
start powershell "-NoExit -Command python -i ServerNew3.py";   
start powershell "-NoExit -Command python -i ServerNew4.py"; 
start powershell "-NoExit -Command python -i ServerNew5.py"; 
start powershell "-NoExit -Command python -i ServerNew6.py";
start powershell "-NoExit -Command python -i ServerNew7.py"; 
start powershell "-NoExit -Command python -i ServerNew8.py";
start powershell "-NoExit -Command python -i ServerNew9.py"; 
start powershell "-NoExit -Command python -i ServerNew10.py";  
start powershell "-NoExit -Command python -i ServerNew11.py"; 
start powershell "-NoExit -Command python -i ServerNew12.py";   
start powershell "-NoExit -Command python -i central_server.py";  Start-Sleep 2
# start powershell "-NoExit -Command python -i user2.py";           Start-Sleep 2
start powershell "-NoExit -Command python -i user.py";             Start-Sleep 30
start powershell "-NoExit -Command python -i draw_plots.py"
start powershell "-NoExit -Command python -i test_kml.py"




