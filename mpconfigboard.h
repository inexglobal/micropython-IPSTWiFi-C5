// IPST-WiFi5 (ESP32-C5). Pin map taken from IPSTWIFI5_Testv2.ino.

#define MICROPY_HW_BOARD_NAME               "IPST-WiFi5"
#define MICROPY_HW_MCU_NAME                 "ESP32-C5"

#define MICROPY_PY_MACHINE_I2S              (0)

// REPL on both native USB and UART0.
#define MICROPY_HW_ENABLE_UART_REPL         (1)

// OLED and I2C connector.
#define MICROPY_HW_I2C0_SCL                 (24)
#define MICROPY_HW_I2C0_SDA                 (23)
