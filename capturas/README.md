# Evidencias de funcionamiento

| Archivo | Qué demuestra |
|---|---|
| `01_wokwi_alarma_caliente_y_ack.png` | Alarma CALIENTE (LED rojo, LCD, relé ON) y reconocimiento con el botón ACK |
| `02_wokwi_normalizado_histeresis.png` | Vuelta a OK a 2.3 °C: compresor OFF por histéresis, LED verde |
| `03_wokwi_pir_evento_acceso.png` | Evento ACCESO del PIR por interrupción |
| `04_wokwi_lcd_modo_manual_remoto.png` | LCD en modo M (manual) tras un comando remoto |
| `05_wokwi_resiliencia_store_forward.png` | Timeout de Wi-Fi, lectura guardada en cola local y reconexión automática |
| `06_hivemq_suscripcion_topicos.png` | Suscripción a la taxonomía de tópicos en el broker HiveMQ |
| `07_thingspeak_dashboard_widgets.png` | Dashboard en la nube: gauge de temperatura y lámparas de Alarma y Compresor |
| `08_thingspeak_graficas_compresor_remoto.png` | Gráficas de ThingSpeak; el salto del compresor es el comando `RELE 1` desde TalkBack |
| `09_thonny_pruebas_unitarias_ok.png` | 7 pruebas unitarias de `control.py` en verde |
| `10_consola_wokwi_pruebas.txt` | Salida real de la Pico: alarmas, ACK, PIR, puerta, comandos, token inválido y Store & Forward |
| `11_consola_thonny_puente_y_consultas.txt` | Salida real del puente, comandos de TalkBack y consultas de históricos en SQLite |
