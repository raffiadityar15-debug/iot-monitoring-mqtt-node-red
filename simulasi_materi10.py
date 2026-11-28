
import time
import random
import json
import threading
import paho.mqtt.client as mqtt

# ================= KONFIGURASI =================
MQTT_BROKER = "localhost"
MQTT_PORT = 1883
MQTT_CLIENT_ID = "PythonDevice-2410010578"

NPM = "2410010578"

TOPIC_SUHU = f"iot/{NPM}/sensor/suhu"
TOPIC_RELAY = f"iot/{NPM}/aktuator/relay"
TOPIC_PWM = f"iot/{NPM}/aktuator/pwm"

INTERVAL_PUBLISH = 3

# ================= STATE GLOBAL =================
relay_state = "OFF"
pwm_value = 0


# ================= CALLBACK MQTT =================
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("[MQTT] Terhubung ke broker")

        client.subscribe(TOPIC_RELAY)
        client.subscribe(TOPIC_PWM)

        print(f"[MQTT] Subscribe: {TOPIC_RELAY}")
        print(f"[MQTT] Subscribe: {TOPIC_PWM}")
    else:
        print(f"[MQTT] Gagal terhubung: {rc}")


def on_message(client, userdata, msg):
    global relay_state, pwm_value

    payload = msg.payload.decode("utf-8").strip()

    print(f"[MQTT] Pesan masuk [{msg.topic}]: {payload}")

    # Kontrol relay virtual GPIO 26
    if msg.topic == TOPIC_RELAY:
        if payload.upper() in ("ON", "1", "TRUE"):
            relay_state = "ON"
        elif payload.upper() in ("OFF", "0", "FALSE"):
            relay_state = "OFF"
        else:
            print("[RELAY] Perintah tidak dikenal")
            return
    
        print(f"[RELAY GPIO 26] {relay_state}")

    # Kontrol PWM virtual GPIO 2 dan GPIO 3
    elif msg.topic == TOPIC_PWM:
        try:
            pwm_value = int(float(payload))
            pwm_value = max(0, min(255, pwm_value))

            print(f"[LED GPIO 2] PWM: {pwm_value}")
            print(f"[LED GPIO 3] PWM: {pwm_value}")

        except ValueError:
            print("[PWM] Nilai tidak valid")


def on_disconnect(client, userdata, rc):
    print(f"[MQTT] Terputus. Kode: {rc}")


# ================= SIMULASI SENSOR =================
def baca_suhu():
    base = 29.0
    noise = random.uniform(-3.0, 3.0)
    return round(base + noise, 2)


# ================= PUBLISH SENSOR =================
def publish_loop(client):
    while True:
        suhu = baca_suhu()

        data = {
            "suhu": suhu,
            "unit": "C",
            "sumber": "simulasi_python"
        }

        client.publish(
            TOPIC_SUHU,
            json.dumps(data),
            qos=0
        )

        print(f"[SENSOR] Suhu: {suhu} °C")

        time.sleep(INTERVAL_PUBLISH)


# ================= MAIN =================
def main():
    client = mqtt.Client(
        client_id=MQTT_CLIENT_ID,
        protocol=mqtt.MQTTv311
    )

    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect

    print(f"[MQTT] Menghubungkan ke {MQTT_BROKER}:{MQTT_PORT}")

    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    client.loop_start()

    time.sleep(1)

    publisher = threading.Thread(
        target=publish_loop,
        args=(client,),
        daemon=True
    )

    publisher.start()

    print("=== SIMULASI ESP32 VIRTUAL ===")
    print("Tekan Ctrl+C untuk menghentikan.")

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("\n[MAIN] Menghentikan simulasi...")
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
