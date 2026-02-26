// Arduino sketch: control LED and buzzer via serial commands
// Commands:
// '1' - LED ON (pin 13)
// '0' - LED OFF
// '2' - Buzzer ON (pin 5)
// '3' - Buzzer OFF

const int LED_PIN = 9;     // LED connected to digital pin 9 (index finger)
const int BUZZER_PIN = 5;  // buzzer connected to digital pin 5 (thumb)
const int RING_LED_PIN = 10; // LED connected to digital pin 10 (ring finger)

void setup() {
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW);
  pinMode(RING_LED_PIN, OUTPUT);
  digitalWrite(RING_LED_PIN, LOW);
  Serial.begin(9600);
}

void loop() {
  if (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '1') {
      digitalWrite(LED_PIN, HIGH);
    } else if (c == '0') {
      digitalWrite(LED_PIN, LOW);
    } else if (c == '2') {
      // Start tone on buzzer pin (1kHz)
      tone(BUZZER_PIN, 1000);
    } else if (c == '3') {
      // Stop tone
      noTone(BUZZER_PIN);
    } else if (c == '4') {
      digitalWrite(RING_LED_PIN, HIGH);
    } else if (c == '5') {
      digitalWrite(RING_LED_PIN, LOW);
    }
  }
}
