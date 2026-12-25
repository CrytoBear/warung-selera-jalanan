// Warung Selera Jalanan: fridge/freezer sensor on an ESP32, simulated in Wokwi.
// Sends the same JSON as the fridge-sim container, but to a public broker.
#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>
#include <LiquidCrystal_I2C.h>

// ---- change these two lines ----
const char* BROKER = "broker.emqx.io";
const char* PREFIX = "warung-YOUR_ID";   // must match mosquitto.conf
// --------------------------------
const int BROKER_PORT = 1883;            // no login: public test broker, never send secrets
const char* FRIDGE_ID = "wokwi-01";
const float LIMIT_C = 5.0;
const unsigned long INTERVAL_MS = 5000;

const int DHT_PIN = 15, DOOR_PIN = 4, BUZZER_PIN = 25, RED_PIN = 26, GREEN_PIN = 27;

DHT dht(DHT_PIN, DHT22);
LiquidCrystal_I2C lcd(0x27, 16, 2);
WiFiClient net;
PubSubClient mqtt(net);

int warmReadings = 0;
unsigned long lastSend = 0, lastTry = 0;

void connectMqtt() {
  if (mqtt.connected() || (lastTry && millis() - lastTry < 3000)) return;
  lastTry = millis();
  String id = "warung-" + String((uint32_t)esp_random(), HEX);
  Serial.printf("MQTT %s ... ", BROKER);
  if (mqtt.connect(id.c_str())) Serial.println("connected");
  else Serial.printf("failed, code %d\n", mqtt.state());
}

void publishTo(const char* kind, const char* json) {
  char topic[96];
  snprintf(topic, sizeof topic, "%s/fridge/%s/%s", PREFIX, FRIDGE_ID, kind);
  bool sent = mqtt.publish(topic, json);
  Serial.printf("%s %s %s\n", sent ? "SENT" : "NOT SENT", topic, json);
}

void readFridge() {
  float temp = dht.readTemperature(), hum = dht.readHumidity();
  bool doorOpen = digitalRead(DOOR_PIN) == HIGH;
  if (isnan(temp) || isnan(hum)) {
    Serial.println("DHT22 read failed");
    return;
  }
  warmReadings = temp > LIMIT_C ? warmReadings + 1 : 0;
  bool alarm = warmReadings >= 3;

  digitalWrite(RED_PIN, alarm);
  digitalWrite(GREEN_PIN, !alarm);
  if (alarm) tone(BUZZER_PIN, 1200, 400);

  char line[17];
  lcd.setCursor(0, 0);
  snprintf(line, sizeof line, "Temp %6.1f C    ", temp);
  lcd.print(line);
  lcd.setCursor(0, 1);
  lcd.print(alarm ? "ALERT: too warm " : doorOpen ? "Door open       " : "OK, door closed ");

  char ts[25] = "";
  time_t t = time(nullptr);
  strftime(ts, sizeof ts, "%Y-%m-%dT%H:%M:%SZ", gmtime(&t));

  char json[200];
  snprintf(json, sizeof json, "{\"fridgeId\":\"%s\",\"tempC\":%.1f,\"humidity\":%.0f,\"doorOpen\":%s,\"ts\":\"%s\"}",
           FRIDGE_ID, temp, hum, doorOpen ? "true" : "false", ts);
  publishTo("telemetry", json);
  if (alarm && (warmReadings - 3) % 6 == 0) {
    snprintf(json, sizeof json, "{\"fridgeId\":\"%s\",\"tempC\":%.1f,\"message\":\"Wokwi fridge above %.1f C for %d readings in a row\",\"ts\":\"%s\"}",
             FRIDGE_ID, temp, LIMIT_C, warmReadings, ts);
    publishTo("alert", json);
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(DOOR_PIN, INPUT_PULLUP);       // switch to GND = door closed
  pinMode(RED_PIN, OUTPUT);
  pinMode(GREEN_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  dht.begin();
  lcd.init();
  lcd.backlight();
  lcd.print("Connecting WiFi");
  WiFi.begin("Wokwi-GUEST", "", 6);
  while (WiFi.status() != WL_CONNECTED) {
    delay(250);
    Serial.print(".");
  }
  Serial.println(" WiFi connected");
  configTime(0, 0, "pool.ntp.org");
  struct tm now;
  getLocalTime(&now, 10000);             // wait for the clock so "ts" is right
  mqtt.setServer(BROKER, BROKER_PORT);
  mqtt.setBufferSize(512);
  lcd.clear();
}

void loop() {
  connectMqtt();
  mqtt.loop();
  if (millis() - lastSend >= INTERVAL_MS) {
    lastSend = millis();
    readFridge();
  }
  delay(10);
}
