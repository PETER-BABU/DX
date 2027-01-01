import os
import re
import sys
import time
import phonenumbers
from datetime import datetime
from phonenumbers import geocoder, carrier, timezone, PhoneNumberType

# Colors
R = "\033[1;31m"
G = "\033[1;32m"
Y = "\033[1;33m"
C = "\033[1;36m"
M = "\033[1;35m"
W = "\033[1;37m"
N = "\033[0m"

# Demo/Local Database (Aap apna authorized database yahan connect kar sakte hain)
DEMO_DB = {
    "6387071869": {
        "name": "Ramjeet",
        "father": "Harishachandra",
        "mobile": "6387071869",
        "alt": "917355582685",
        "address": "S/O Harishachandra!!Village gadora!!Gadaura Kannauj!Uttar Pradesh!209731",
        "circle": "JIO UPE"
    }
}

CREDITS = 29

def clear():
    os.system("clear" if os.name != "nt" else "cls")

def type_print(text, delay=0.008):
    for char in text:
        sys.stdout.write(char)
        sys.stdout.flush()
        time.sleep(delay)
    print()

def print_line(length=42, color=M, delay=0.002):
    line_str = "━" * length
    sys.stdout.write(color)
    for ch in line_str:
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(delay)
    print(N)

def spinner(text="SCANNING", duration=1.0):
    frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    end_time = time.time() + duration
    i = 0
    sys.stdout.write(C)
    while time.time() < end_time:
        sys.stdout.write(f"\r{Y}[{frames[i % len(frames)]}] {text}...{N}")
        sys.stdout.flush()
        time.sleep(0.08)
        i += 1
    sys.stdout.write(f"\r{G}[✓] {text} COMPLETE!{N}   \n")

def progress_bar(duration=0.8):
    total = 20
    sys.stdout.write(Y + "LOADING: " + N + "[")
    for i in range(total + 1):
        sys.stdout.write(C + "█" + N)
        sys.stdout.flush()
        time.sleep(duration / total)
    print(Y + "] 100%" + N)

def input_with_line(prompt):
    val = input(prompt).strip()
    print_line(20, C, delay=0.001)
    return val

def banner():
    clear()
    print(C + """
╔══════════════════════════════════════╗
║                                      ║
║          BROKEN NADEEM               ║
║           PHONE INFO PRO             ║
║                                      ║
║          VERSION 2.0                 ║
║         NUMBER ANALYZER              ║
║                                      ║
╚══════════════════════════════════════╝
""" + N)
    print_line(42, M, delay=0.001)

def get_type(number):
    types = {
        PhoneNumberType.MOBILE: "MOBILE",
        PhoneNumberType.FIXED_LINE: "LANDLINE",
        PhoneNumberType.FIXED_LINE_OR_MOBILE: "FIXED/MOBILE",
        PhoneNumberType.TOLL_FREE: "TOLL FREE",
        PhoneNumberType.PREMIUM_RATE: "PREMIUM RATE",
        PhoneNumberType.SHARED_COST: "SHARED COST",
        PhoneNumberType.VOIP: "VOIP",
        PhoneNumberType.PERSONAL_NUMBER: "PERSONAL",
        PhoneNumberType.PAGER: "PAGER",
        PhoneNumberType.UAN: "UAN",
        PhoneNumberType.VOICEMAIL: "VOICEMAIL"
    }
    return types.get(phonenumbers.number_type(number), "UNKNOWN")

def clean_and_parse(raw):
    """Space remove karta hai aur country code auto add karta hai (+91)"""
    cleaned = re.sub(r"[\s\-\(\)\.]+", "", raw)

    if not cleaned:
        raise phonenumbers.NumberParseException(
            phonenumbers.NumberParseException.NOT_A_NUMBER, "Empty number"
        )

    # Agar + ya country code nahi hai
    if not cleaned.startswith("+"):
        if len(cleaned) == 10:
            cleaned = "+91" + cleaned
        elif len(cleaned) == 11 and cleaned.startswith("0"):
            cleaned = "+91" + cleaned[1:]
        elif len(cleaned) == 12 and cleaned.startswith("91"):
            cleaned = "+" + cleaned
        else:
            cleaned = "+" + cleaned

    return phonenumbers.parse(cleaned, "IN")

def get_record_details(national_digits, operator, region):
    """Owner details return karta hai (Demo DB + Metadata fallback)"""
    if national_digits in DEMO_DB:
        return DEMO_DB[national_digits]

    # Fallback demo record using real metadata
    op = operator.upper() if operator != "UNAVAILABLE" else "UNKNOWN"
    reg = region.upper() if region != "UNAVAILABLE" else "INDIA"
    return {
        "name": "NOT VERIFIED (DEMO)",
        "father": "NOT AVAILABLE",
        "mobile": national_digits,
        "alt": "N/A",
        "address": f"LOCATION METADATA: {reg}, INDIA",
        "circle": f"{op} {reg}"
    }

def show(label, value):
    print(f"{W}{label:<19}{N}: {C}{value}{N}")

def analyze():
    global CREDITS
    banner()

    print(Y + "ENTER NUMBER (COUNTRY CODE OPTIONAL - +91 AUTO ADD)")
    print("Example: 6387071869  ya  +91 76898 51448" + N)
    print_line(42, M)

    raw = input_with_line(G + "TARGET NUMBER: " + N)

    try:
        spinner("PARSING NUMBER FORMAT", 0.7)
        number = clean_and_parse(raw)

        if not phonenumbers.is_possible_number(number):
            print(R + "\n[!] INVALID NUMBER FORMAT!" + N)
            input_with_line(Y + "PRESS ENTER TO CONTINUE..." + N)
            return

        spinner("FETCHING METADATA & RECORDS", 1.0)
        progress_bar(0.7)

        valid = phonenumbers.is_valid_number(number)
        international = phonenumbers.format_number(
            number, phonenumbers.PhoneNumberFormat.INTERNATIONAL
        )
        national = phonenumbers.format_number(
            number, phonenumbers.PhoneNumberFormat.NATIONAL
        )
        national_digits = re.sub(r"\D", "", national)
        if len(national_digits) > 10:
            national_digits = national_digits[-10:]

        region = geocoder.description_for_number(number, "en") or "UNAVAILABLE"
        operator = carrier.name_for_number(number, "en") or "UNAVAILABLE"
        zones = timezone.time_zones_for_number(number)
        zone = ", ".join(zones) if zones else "UNAVAILABLE"
        number_type = get_type(number)

        record = get_record_details(national_digits, operator, region)

        # Decrement Credits
        if CREDITS > 0:
            CREDITS -= 1

        now_str = datetime.now().strftime("%d %b %Y %I:%M %p")

        clear()
        # ---------------- EXACT OWNER DETAILS FORMAT ----------------
        print_line(20, M, delay=0.001)
        type_print(C + "📋 MOBILE NUMBER INFO" + N, 0.01)
        print_line(20, M, delay=0.001)
        type_print(f"{W}🕐 {now_str}{N}", 0.008)
        type_print(f"{W}📱 NUMBER: {C}{record['mobile']}{N}", 0.008)
        type_print(f"{W}📊 TOTAL RECORDS: {G}1{N}", 0.008)
        print_line(20, M, delay=0.001)
        type_print(Y + "👤 RECORD 1/1" + N, 0.01)

        type_print(f"├👤 {W}NAME:{N} {G}{record['name']}{N}", 0.008)
        type_print(f"├😊 {W}FATHER:{N} {C}{record['father']}{N}", 0.008)
        type_print(f"├📱 {W}MOBILE:{N} {C}{record['mobile']}{N}", 0.008)
        type_print(f"├📞 {W}ALT NUMBER:{N} {C}{record['alt']}{N}", 0.008)
        type_print(f"├🏠 {W}ADDRESS:{N} {W}{record['address']}{N}", 0.008)
        type_print(f"├📡 {W}CIRCLE:{N} {M}{record['circle']}{N}", 0.008)

        print()
        print_line(20, M, delay=0.001)
        type_print(f"{Y}💰 CREDITS LEFT: {G}{CREDITS}{N}", 0.008)
        type_print(f"{Y}👑 BOT MADE BY : {C}@Anony_bots{N}", 0.008)
        type_print(f"{Y}📄 PART 1 / 1{N}", 0.008)
        print_line(20, M, delay=0.001)

        # ---------------- PHONENUMBERS METADATA SECTION ----------------
        print(G + "\n         NUMBER ANALYSIS REPORT" + N)
        print_line(42, M)
        data = [
            ("International", international),
            ("National Format", national),
            ("Country Code", "+" + str(number.country_code)),
            ("Country/Region", region),
            ("Valid Number", "YES" if valid else "NOT CONFIRMED"),
            ("Possible Number", "YES"),
            ("Number Type", number_type),
            ("Carrier Metadata", operator),
            ("Timezone", zone),
            ("Extension", number.extension or "NONE")
        ]
        for label, value in data:
            show(label, value)
        print_line(42, M)

        # Save Report
        report = [
            f"📋 MOBILE NUMBER INFO - {now_str}",
            f"📱 NUMBER: {record['mobile']}",
            f"👤 NAME: {record['name']}",
            f"😊 FATHER: {record['father']}",
            f"📞 ALT NUMBER: {record['alt']}",
            f"🏠 ADDRESS: {record['address']}",
            f"📡 CIRCLE: {record['circle']}",
            "",
            *[f"{k}: {v}" for k, v in data],
            f"CREDITS LEFT: {CREDITS}",
            "BOT MADE BY: @Anony_bots"
        ]
        with open("phone_report.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(report))

        print(G + "\n[+] REPORT SAVED SUCCESSFULLY" + N)
        print(C + "FILE: phone_report.txt" + N)

    except phonenumbers.NumberParseException as e:
        print(R + f"\nNUMBER ERROR: {e}" + N)

    input_with_line(Y + "\nPRESS ENTER TO CONTINUE..." + N)

def main():
    while True:
        banner()
        print(G + "[1] ANALYZE PHONE NUMBER")
        print("[2] EXIT" + N)
        print_line(42, M)

        choice = input_with_line(Y + "SELECT OPTION: " + N)

        if choice == "1":
            analyze()
        elif choice == "2":
            print(G + "THANK YOU FOR USING PHONE INFO PRO!" + N)
            break
        else:
            print(R + "INVALID OPTION!" + N)
            input_with_line("PRESS ENTER TO CONTINUE..." + N)

if __name__ == "__main__":
    main()
