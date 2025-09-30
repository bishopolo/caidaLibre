import tkinter as tk
from tkinter import messagebox
import serial
import serial.tools.list_ports
import time
import threading
import os
import queue

PORT = "/dev/cu.usbserial-110"
BAUD = 9600

# Crear archivo en la carpeta actual
filename = os.path.join(os.getcwd(), "resultados.txt")

# Variables de control
start_time = None
listening = False
max_wait = 10  # tiempo máximo en segundos esperando sensor2

# Cola para comunicación entre hilos
message_queue = queue.Queue()

def iniciar_experimento():
    global listening, start_time
    listening = True
    start_time = None
    update_gui("Esperando sensores...")
    start_button.config(state="disabled")  # desactivar botón mientras mide

def find_available_port():
    """Encuentra un puerto serial disponible"""
    ports = list(serial.tools.list_ports.comports())
    for port in ports:
        if 'usbserial' in port.device or 'ttyUSB' in port.device or 'ttyACM' in port.device:
            try:
                # Intentar abrir el puerto brevemente para ver si está disponible
                test_ser = serial.Serial(port.device, BAUD, timeout=0.1)
                test_ser.close()
                return port.device
            except:
                continue
    return None

def escuchar_serial():
    global listening, start_time
    
    # Intentar con el puerto por defecto primero
    port_to_use = PORT
    try:
        ser = serial.Serial(port_to_use, BAUD, timeout=1)
    except Exception as e:
        # Si falla, buscar un puerto disponible
        message_queue.put(("error", f"No se pudo abrir {port_to_use}: {e}"))
        alternative_port = find_available_port()
        if alternative_port:
            message_queue.put(("info", f"Intentando con puerto alternativo: {alternative_port}"))
            try:
                ser = serial.Serial(alternative_port, BAUD, timeout=1)
                port_to_use = alternative_port
            except Exception as e2:
                message_queue.put(("error", f"No se pudo abrir ningún puerto serial. Último error: {e2}"))
                return
        else:
            message_queue.put(("error", "No se encontró ningún puerto serial disponible"))
            return
    
    message_queue.put(("info", f"Puerto serial {port_to_use} abierto correctamente"))
    
    try:
        while True:
            if ser.in_waiting > 0:
                linea = ser.readline().decode().strip()

                if listening:
                    if linea == "sensor1Activado" and start_time is None:
                        # Arranca cronómetro
                        start_time = time.time()
                        message_queue.put(("update", "Sensor 1 detectado, cronómetro iniciado"))

                        # Hilo de seguridad: cancelar si no llega sensor2
                        threading.Thread(target=timeout_checker, daemon=True).start()

                    elif linea == "sensor2Activado" and start_time is not None:
                        # Detiene cronómetro
                        end_time = time.time()
                        elapsed = end_time - start_time
                        guardar_resultado(elapsed)

                        message_queue.put(("update", f"Tiempo medido: {elapsed:.3f} s"))
                        message_queue.put(("enable_button", None))
                        listening = False
                        start_time = None
    except Exception as e:
        message_queue.put(("error", f"Error en comunicación serial: {e}"))
    finally:
        if 'ser' in locals():
            ser.close()

def timeout_checker():
    """ Cancela si sensor2 no llega en max_wait segundos """
    global listening, start_time
    time.sleep(max_wait)
    if listening and start_time is not None:
        message_queue.put(("update", "⚠ No se detectó el sensor 2"))
        message_queue.put(("enable_button", None))
        listening = False
        start_time = None

def guardar_resultado(valor):
    with open(filename, "a") as f:
        f.write(f"{valor:.3f} segundos\n")

def update_gui(message):
    """Actualiza la GUI de forma thread-safe"""
    result_label.config(text=message)

def process_messages():
    """Procesa mensajes de los hilos de forma thread-safe"""
    try:
        while True:
            msg_type, msg_content = message_queue.get_nowait()
            
            if msg_type == "update":
                update_gui(msg_content)
            elif msg_type == "enable_button":
                start_button.config(state="normal")
            elif msg_type == "error":
                messagebox.showerror("Error", msg_content)
            elif msg_type == "info":
                update_gui(msg_content)
                
    except queue.Empty:
        pass
    
    # Programar la siguiente verificación
    root.after(100, process_messages)

# --- INTERFAZ GRÁFICA ---
root = tk.Tk()
root.title("Medidor de caída libre")

start_button = tk.Button(root, text="Iniciar", command=iniciar_experimento, font=("Arial", 14))
start_button.pack(pady=10)

result_label = tk.Label(root, text="Listo para iniciar", font=("Arial", 12))
result_label.pack(pady=10)

# Iniciar procesamiento de mensajes
process_messages()

# Hilo para escuchar Arduino sin bloquear la GUI
threading.Thread(target=escuchar_serial, daemon=True).start()

root.mainloop()
