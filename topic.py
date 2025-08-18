import paho.mqtt.client as mqtt

def on_connect(client, userdata, flags, rc):
    print("Connected with code", rc)
    client.subscribe("#")  # подписка на все топики

def on_message(client, userdata, msg):
    print(f"TOPIC: {msg.topic}, PAYLOAD: {msg.payload.decode()}")

client = mqtt.Client()
client.username_pw_set("my_user", "tilek123")
client.on_connect = on_connect
client.on_message = on_message

client.connect("localhost", 1883, 60)
client.loop_forever()
