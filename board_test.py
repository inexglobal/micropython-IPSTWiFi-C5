# board_test.py - โปรแกรมทดสอบบอร์ด IPST-WiFi5 (ESP32-C5) ภาษา MicroPython
# พอร์ตจาก IPSTWIFI5_Testv2.ino ใช้กับ firmware IPST-WiFi5-v1.29.0.bin
# ใช้โมดูล display, buzzer, knob, switch ที่อยู่ใน firmware แล้ว ไม่ต้องติดตั้งไลบรารีเพิ่ม
#
# วิธีรัน:  เปิดไฟล์นี้ใน Thonny แล้วกด Run   หรือ   mpremote run board_test.py
# หยุด:    Ctrl+C
#
# ขา: ADC 3,5,2,4,6 | POT 1 | DIG 8,9,10 (Active LOW) | OLED SDA23 SCL24 @0x3C
#     Piezo 26 | NeoPixel x3 = 25 | NeoPixel x1 (สถานะ) = 27 | SW 0 (Active LOW) | LED แดง 7

import time
from machine import Pin, ADC
import neopixel, network
import display, buzzer, knob, switch

ADC_PINS = (3, 5, 2, 4, 6)
DIG_PINS = (8, 9, 10)
PIN_POT, PIN_NEO3, PIN_NEO1, PIN_LED = 1, 25, 27, 7
OLED_ADDR = 0x3C
ADC_ON, ADC_OFF = 1000, 1400
ADC_TONES = (523, 587, 659, 698, 784)
DIG_TONES = (880, 988, 1047)
SW_TONE = 1500
MODES = ("HUE", "BRIGHT", "RAINBOW", "INPUTS")
DEBOUNCE_MS = 25

# ---------------- ฮาร์ดแวร์ ----------------
def mk_adc(p):
    a = ADC(Pin(p))
    a.atten(ADC.ATTN_11DB)          # วัดได้ 0 - ~3.1V
    return a

pot = knob.adc
adcs = [mk_adc(p) for p in ADC_PINS]
digs = [Pin(p, Pin.IN, Pin.PULL_UP) for p in DIG_PINS]
led = Pin(PIN_LED, Pin.OUT, value=0)
np3 = neopixel.NeoPixel(Pin(PIN_NEO3), 3)
np1 = neopixel.NeoPixel(Pin(PIN_NEO1), 1)

def raw12(a):                        # 0-4095 เหมือน analogRead
    return a.read()

def mv(a):
    return a.read_uv() // 1000

# ---------------- เสียง ----------------
_beep_end = 0

def beep(freq, ms):                  # ไม่บล็อก (ปิดใน loop)
    global _beep_end
    buzzer.on(freq)
    _beep_end = time.ticks_add(time.ticks_ms(), ms)

def beep_blocking(freq, ms):
    buzzer.on(freq); time.sleep_ms(ms); buzzer.off()

def beep_service():
    global _beep_end
    if _beep_end and time.ticks_diff(time.ticks_ms(), _beep_end) >= 0:
        buzzer.off(); _beep_end = 0

# ---------------- สี ----------------
def hue_rgb(h):                      # h 0-65535 สีเต็ม
    h = h & 0xFFFF
    sector = h * 6 // 65536
    frac = (h * 6 % 65536) * 255 // 65536
    q, t = 255 - frac, frac
    return ((255, t, 0), (q, 255, 0), (0, 255, t),
            (0, q, 255), (t, 0, 255), (255, 0, q))[sector]

def scale(c, b):                     # b 0-255
    return tuple(x * b // 255 for x in c)

# ---------------- OLED ----------------
def show():                          # จอหลุดระหว่างทดสอบต้องไม่ทำให้โปรแกรมหยุด
    try:
        display.show()
    except OSError:
        display.connected = False
        print("[FAIL] OLED disconnected")

def oled_msg(l1, l2=None, l3=None):
    if not display.connected: return
    display.fill(0)
    display.text("== SELF TEST ==", 0, 0)
    display.text(l1, 0, 16)
    if l2: display.text(l2, 0, 32)
    if l3: display.text(l3, 0, 48)
    show()

def i2c_scan():
    return [a for a in display.i2c.scan() if 0x08 <= a <= 0x77]

# ---------------- WiFi ----------------
WIFI_SEC = ("OPEN", "WEP", "WPA", "WPA2", "WPA/WPA2", "WPA2-ENT", "WPA3", "WPA2/WPA3")

def ssid_text(b):
    if not b.strip(b"\0"): return "(hidden)"
    try:
        return b.decode()
    except UnicodeError:
        return str(b)

def wifi_test():                     # ค้นหาเครือข่ายทั้ง 2.4 และ 5 GHz (บล็อกหลายวินาที)
    print("[TEST] WiFi scan ...")
    oled_msg("WiFi scan", "2.4 + 5 GHz ...")
    wlan = network.WLAN(network.STA_IF)
    try:
        wlan.active(True)
        nets = sorted(wlan.scan(), key=lambda n: -n[3])   # สัญญาณแรงสุดก่อน
    except OSError as e:
        print("[FAIL] WiFi scan:", e)
        oled_msg("WiFi FAIL", str(e)[:16])
        time.sleep(2)
        return
    finally:
        wlan.active(False)
    n5 = sum(1 for n in nets if n[2] > 14)
    n24 = len(nets) - n5
    if nets:
        print("[OK]   WiFi: %d network(s), 2.4GHz=%d, 5GHz=%d" % (len(nets), n24, n5))
    else:
        print("[WARN] WiFi: no network found")
    for ssid, _, ch, rssi, sec, _ in nets:
        print("       %4d dBm  ch%-3d %-6s %-9s %s" % (
            rssi, ch, "5GHz" if ch > 14 else "2.4GHz",
            WIFI_SEC[sec] if sec < len(WIFI_SEC) else "sec%d" % sec, ssid_text(ssid)))
    if display.connected:            # จอแสดง 5 เครือข่ายที่แรงที่สุด (ฟอนต์มีเฉพาะ ASCII)
        display.fill(0)
        display.text("2.4G:%d 5G:%d" % (n24, n5), 0, 0)
        for i, n in enumerate(nets[:5]):
            name = "".join(chr(c) if 32 <= c < 127 else "?" for c in n[0][:10]) if n[0].strip(b"\0") else "(hidden)"
            display.text("%-10s %s%d" % (name, "*" if n[2] > 14 else " ", n[3]), 0, 14 + i * 10)
        show()
    time.sleep(3)

# ---------------- Self-test ----------------
def self_test():
    print("\n===== IPST-WiFi5 SELF TEST =====")
    if display.init():
        print("[OK]   OLED SSD1306 @0x3C")
    else:
        print("[FAIL] OLED not found @0x3C (SDA=23, SCL=24)")
    if display.connected:
        display.fill(1); show(); time.sleep_ms(400)
        display.fill(0); display.rect(0, 0, 128, 64, 1)
        display.text("IPST-WiFi5", 24, 20); display.text("Board Tester", 16, 40)
        show()
    time.sleep(1)

    found = i2c_scan()
    print("[TEST] I2C scan: %d device(s)" % len(found))
    for a in found: print("       0x%02X" % a)
    if display.connected:
        display.fill(0); display.text("I2C SCAN: %d" % len(found), 0, 0)
        for i, a in enumerate(found[:12]):
            display.text("0x%02X" % a, (i // 6) * 64, 12 + (i % 6) * 9)
        show()
    time.sleep_ms(2500)

    oled_msg("Piezo GPIO26", "Playing scale")
    for f in ADC_TONES + DIG_TONES: beep_blocking(f, 90)

    oled_msg("NeoPixel x3 G25", "R / G / B")
    for c in ((60, 0, 0), (0, 60, 0), (0, 0, 60)):
        for p in range(3):
            np3.fill((0, 0, 0)); np3[p] = c; np3.write(); time.sleep_ms(250)
    np3.fill((60, 60, 60)); np3.write(); time.sleep_ms(400)
    np3.fill((0, 0, 0)); np3.write()

    for name, c in (("RED", (60, 0, 0)), ("GREEN", (0, 60, 0)),
                    ("BLUE", (0, 0, 60)), ("WHITE", (60, 60, 60))):
        np1[0] = c; np1.write(); oled_msg("NeoPixel x1 G27", name); time.sleep_ms(350)
    np1[0] = (0, 0, 0); np1.write()

    oled_msg("Red LED GPIO7", "Blink x3")
    for _ in range(3):
        led.on(); time.sleep_ms(250); led.off(); time.sleep_ms(250)

    print("[TEST] ADC readings:")
    if display.connected: display.fill(0); display.text("== ADC TEST ==", 0, 0)
    for i, (g, a) in enumerate([(PIN_POT, pot)] + list(zip(ADC_PINS, adcs))):
        r, m = raw12(a), mv(a)
        print("       GPIO%-2d raw=%4d  %4d mV%s" % (g, r, m, "  (POT)" if i == 0 else ""))
        if display.connected: display.text("G%-2d %4d %4dmV" % (g, r, m), 0, 10 + i * 9)
    if display.connected: show()
    time.sleep(2)

    wifi_test()

    stuck = [str(p) for p, d in zip(DIG_PINS, digs) if d.value() == 0]
    if switch.value(): stuck.append("0")
    if not stuck:
        print("[OK]   Digital inputs idle HIGH")
        oled_msg("Inputs idle: OK", "Test inputs now", "SW0 = LED mode")
        beep_blocking(1319, 80); time.sleep_ms(40); beep_blocking(1568, 120)
    else:
        print("[WARN] Inputs LOW at start (GPIO):", " ".join(stuck))
        oled_msg("WARN: input LOW", "GPIO:", " ".join(stuck))
        for _ in range(3): beep_blocking(300, 150); time.sleep_ms(100)
    time.sleep_ms(1500)
    print("===== SELF TEST DONE =====")
    return found

# ---------------- หน้าจอหลัก ----------------
def draw_bar(slot, gpio, val, active):
    top, h, w = 12, 33, 13
    x = slot * 16
    display.rect(x, top, w, h, 1)
    fill = val * (h - 2) // 4095
    display.fill_rect(x + 1, top + h - 1 - fill, w - 2, fill, 1)
    if slot > 0:
        display.pixel(x - 1, top + h - 1 - ADC_ON * (h - 2) // 4095, 1)
    if active:
        display.fill_rect(x, top + h + 1, w, 9, 1)
    display.text(str(gpio), x + (4 if gpio < 10 else 0), top + h + 2, 0 if active else 1)

def draw_screen(st):
    display.fill(0)
    display.text("IPST-WiFi5", 0, 0)
    display.text(MODES[st["mode"]][:5], 86, 0)
    display.hline(0, 9, 128, 1)
    draw_bar(0, PIN_POT, st["pot"], False)
    for i, g in enumerate(ADC_PINS):
        draw_bar(i + 1, g, st["adc"][i], st["act"][i])
    for i, lab in enumerate(("8", "9", "10", "S0")):
        on = st["dig"][i] if i < 3 else st["sw"]
        y = 12 + i * 11
        (display.fill_rect if on else display.rect)(98, y, 9, 9, 1)
        display.text(lab, 110, y + 1)
    d = st["detail"]
    g, a, v = (PIN_POT, pot, st["pot"]) if d == 0 else (ADC_PINS[d - 1], adcs[d - 1], st["adc"][d - 1])
    display.text("G%d=%4d %4dmV" % (g, v, mv(a)), 0, 56)
    show()

# ---------------- main ----------------
def main():
    i2c_list = self_test()
    st = {
        "pot": raw12(pot),
        "adc": [raw12(a) for a in adcs],
        "dig": [d.value() == 0 for d in digs],
        "sw": switch.value() == 1,
        "mode": 0, "detail": 0,
    }
    st["act"] = [v < ADC_ON for v in st["adc"]]
    cnt_adc, cnt_dig = [0] * 5, [0] * 3
    deb = [0] * 4
    dig_prev, sw_prev = list(st["dig"]), st["sw"]
    rainbow = 0
    i2c_changed_at = 0
    t_pix = t_oled = t_ser = t_det = t_i2c = time.ticks_ms()

    while True:
        now = time.ticks_ms()
        changed = False
        beep_service()

        # อ่านอินพุต + debounce
        for i in range(4):
            raw = digs[i].value() == 0 if i < 3 else switch.value() == 1
            cur = st["dig"][i] if i < 3 else st["sw"]
            if raw != cur and time.ticks_diff(now, deb[i]) > DEBOUNCE_MS:
                deb[i] = now
                if i < 3: st["dig"][i] = raw
                else: st["sw"] = raw
        st["pot"] = (st["pot"] * 3 + raw12(pot)) // 4
        for i in range(5):
            st["adc"][i] = (st["adc"][i] * 3 + raw12(adcs[i])) // 4

        # ADC hysteresis
        for i in range(5):
            v = st["adc"][i]
            if not st["act"][i] and v < ADC_ON:
                st["act"][i] = True; cnt_adc[i] += 1; changed = True
                beep(ADC_TONES[i], 80)
                print(">> ADC GPIO%d LOW  (%d, count %d)" % (ADC_PINS[i], v, cnt_adc[i]))
            elif st["act"][i] and v > ADC_OFF:
                st["act"][i] = False; changed = True
                print(">> ADC GPIO%d HIGH (%d)" % (ADC_PINS[i], v))

        for i in range(3):
            if st["dig"][i] != dig_prev[i]:
                changed = True
                if st["dig"][i]:
                    cnt_dig[i] += 1; beep(DIG_TONES[i], 80)
                    print(">> GPIO%d PRESSED (count %d)" % (DIG_PINS[i], cnt_dig[i]))
                else:
                    print(">> GPIO%d released" % DIG_PINS[i])
                dig_prev[i] = st["dig"][i]

        if st["sw"] != sw_prev:
            changed = True
            if st["sw"]:
                st["mode"] = (st["mode"] + 1) % len(MODES); beep(SW_TONE, 60)
                print(">> SW0 PRESSED -> LED mode", MODES[st["mode"]])
            sw_prev = st["sw"]

        any_act = st["sw"] or any(st["dig"]) or any(st["act"])
        led.value(1 if any_act or (now % 1000) < 100 else 0)

        if time.ticks_diff(now, t_i2c) >= 3000:
            t_i2c = now
            lst = i2c_scan()
            if lst != i2c_list:
                print(">> I2C bus changed: %d device(s)" % len(lst), ["0x%02X" % a for a in lst])
                beep(2000 if len(lst) > len(i2c_list) else 400, 120)
                if OLED_ADDR in lst and not display.connected:
                    display.init()       # เสียบจอกลับเข้ามา
                i2c_list = lst; i2c_changed_at = now; changed = True

        if time.ticks_diff(now, t_det) >= 1000:
            t_det = now; st["detail"] = (st["detail"] + 1) % 6

        if time.ticks_diff(now, t_pix) >= 20:
            t_pix = now
            m, p = st["mode"], st["pot"]
            if m == 0:
                np3.fill(scale(hue_rgb(p * 16), 60))
            elif m == 1:
                b = p * 255 // 4095; np3.fill((b, b, b))
            elif m == 2:
                rainbow = (rainbow + 50 + p * 1950 // 4095) & 0xFFFF
                for i in range(3): np3[i] = scale(hue_rgb(rainbow + i * 21845), 60)
            else:
                a = st["act"]
                grp = (a[0] or a[1] or a[2], a[3] or a[4], any(st["dig"]) or st["sw"])
                for i in range(3): np3[i] = (80, 0, 0) if grp[i] else (0, 3, 0)
            np3.write()
            if i2c_changed_at and time.ticks_diff(now, i2c_changed_at) < 1500:
                np1[0] = (0, 0, 60) if (now // 150) & 1 else (0, 0, 0)
            elif any_act:
                np1[0] = (60, 0, 0)
            else:
                np1[0] = (0, 5, 0)
            np1.write()

        if display.connected and (changed or time.ticks_diff(now, t_oled) >= 100):
            t_oled = now; draw_screen(st)

        if time.ticks_diff(now, t_ser) >= 500:
            t_ser = now
            print("POT G1=%4d | ADC %s | DIG %s SW0=%d | LED=%s" % (
                st["pot"],
                " ".join("G%d=%4d%s" % (g, v, "*" if a else " ")
                         for g, v, a in zip(ADC_PINS, st["adc"], st["act"])),
                " ".join("G%d=%d" % (g, d) for g, d in zip(DIG_PINS, st["dig"])),
                st["sw"], MODES[st["mode"]]))

try:
    main()
except KeyboardInterrupt:
    print("หยุดทดสอบ")
finally:                             # ปิดเสียงและไฟทั้งหมดเมื่อหยุด
    buzzer.off()
    led.off()
    np3.fill((0, 0, 0)); np3.write()
    np1.fill((0, 0, 0)); np1.write()
