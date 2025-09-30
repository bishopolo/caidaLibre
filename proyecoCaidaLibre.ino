// int sensorIR = 7;     
// int led = 8;
// int buzzer = 3;
// int valor = 1;
// const int LDR_PIN = A0;  int valorLDR = 0;
// void setup() {
//   pinMode(sensorIR, INPUT);
//   pinMode(led, OUTPUT);
//   pinMode(buzzer, OUTPUT);
//   Serial.begin(9600);
// }

// void loop() {
//   valor = digitalRead(sensorIR);
//    valorLDR = analogRead(LDR_PIN);   
//   Serial.println(valorLDR);   
//   // Serial.print("sensor arriba : ");
//   // Serial.println(valor);

//   if(valor == 0){
//     // digitalWrite(buzzer, HIGH);
//     // digitalWrite(led, HIGH);
//   }else{
//     // digitalWrite(buzzer, LOW);
//     // digitalWrite(led, LOW);
//   }
//   valor = 1;
  
//   delay(100);
// }


int sensorIR = 7;        // Sensor IR (arriba)
const int LDR_PIN = A0;  // Fotoresistor (abajo)
int valorIR = 1;
int valorLDR = 0;

int umbralLDR = 0;      
bool esperando = false; 
unsigned long tiempoInicio = 0;
unsigned long tiempoLimite = 5000; // 5 segundos máximo de espera

void setup() {
  pinMode(sensorIR, INPUT);
  Serial.begin(9600);

  // Calibrar umbral inicial
  int lecturaBase = analogRead(LDR_PIN);
  umbralLDR = lecturaBase - 10;
  Serial.print("Umbral LDR inicial: ");
  Serial.println(umbralLDR);
}

void loop() {
  valorIR = digitalRead(sensorIR);
  valorLDR = analogRead(LDR_PIN);

  // --- SENSOR 1: inicio de la caída ---
  if (!esperando && valorIR == 0) { 
    tiempoInicio = millis();   

    // recalibrar umbral justo al iniciar la caída
    int lecturaBase = analogRead(LDR_PIN);
    umbralLDR = lecturaBase - 10;

    esperando = true;          
    Serial.println("sensor1Activado");
  }

  // --- SENSOR 2: fin de la caída ---
  if (esperando && valorLDR < umbralLDR) {
    unsigned long tiempoFinal = millis();
    unsigned long diferencia = tiempoFinal - tiempoInicio;

    Serial.println("sensor2Activado");
    Serial.print("Tiempo medido: ");
    Serial.print(diferencia);
    Serial.println(" ms");

    esperando = false; // reiniciar para otro intento
    delay(300);        // pausa corta para evitar lecturas repetidas
  }

  // --- CONTROL DE ERROR ---
  if (esperando && (millis() - tiempoInicio > tiempoLimite)) {
    Serial.println("⚠ Error: El objeto nunca llegó al sensor2");
    esperando = false; // reinicia
  }

  delay(50);
}



