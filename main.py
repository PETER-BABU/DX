import os
import re
import sys
import time
from datetime import datetime
import phonenumbers
from phonenumbers import geocoder, carrier, timezone, PhoneNumberType
import requests

# =========================================================
# AUTHORIZED KYC / AADHAAR VERIFICATION API CONFIG
# Apna authorized API endpoint aur key yahan dalein
# =========================================================
API_URL = "https://your-authorized-kyc-provider.com/api/aadhaar-verify"
API_KEY = "YOUR_OFFICIAL_API_KEY"
API_TIMEOUT = 10

# Colors
R = "\033[1;31m"
G = "\033[1;32m"
Y = "\033[1;33m"
C = "\033[1;36m"
M = "\033[1;35m"
W = "\033[1;37m"
N = "\033[0m"

CREDITS = 29


def clear():
    os.system("clear" if os.name != "nt" else "cls")


def type_print(text, delay=0.006):
    for char in text:
        sys.stdout.write(char)
        sys.stdout.flush()
        time.sleep(delay)
    print()


def print_line(length=42, color=M, delay=0.0015):
    line_str = "━" * length
    sys.stdout.write(color)
    for ch in line_str:
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(delay)
    print(N)


def spinner(text="SCANNING", duration=0.9):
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


def progress_bar(duration=0.7):
    total = 20
    sys.stdout.write(Y + "LOADING: " + N + "[")
    for _ in range(total + 1):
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
    """Spaces/dashes remove karta hai aur +91 auto add karta hai"""
    cleaned = re.sub(r"[\s\-\(\)\.]+", "", raw)

    if not cleaned:
        raise phonenumbers.NumberParseException(
            phonenumbers.NumberParseException.NOT_A_NUMBER,
            "Empty number"
        )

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


def fetch_authorized_kyc(national_digits, operator, region):
    """
    Authorized API se Aadhaar/KYC details verify karta hai.
    Agar API key configured na ho ya API fail ho to telecom metadata fallback deta hai.
    """
    op = operator.upper() if operator != "UNAVAILABLE" else "UNKNOWN"
    reg = region.upper() if region != "UNAVAILABLE" else "INDIA"

    if API_URL and API_KEY and "YOUR_OFFICIAL_API_KEY" not in API_KEY:
        try:
            response = requests.post(
                API_URL,
                headers={
                    "Authorization": f"Bearer {API_KEY}",
                    "Content-Type": "application/json"
                },
                json={"mobile": national_digits},
                timeout=API_TIMEOUT
            )
            if response.status_code == 200:
                data = response.json()
                return {
                    "name": data.get("name", "NOT AVAILABLE"),
                    "father": data.get("father_name", data.get("father", "NOT AVAILABLE")),
                    "mobile": national_digits,
                    "alt": data.get("alt_number", data.get("alt", "N/A")),
                    "address": data.get("address", "NOT AVAILABLE"),
                    "circle": data.get("circle", f"{op} {reg}"),
                    "verified": True
                }
        except Exception:
            pass

    # Clean metadata fallback (No duplicate INDIA)
    location_text = reg if "INDIA" in reg else f"{reg}, INDIA"
    return {
        "name": "VERIFICATION REQUIRED (AUTHORIZED API)",
        "father": "NOT AVAILABLE",
        "mobile": national_digits,
        "alt": "N/A",
        "address": f"LOCATION METADATA: {location_text}",
        "circle": f"{op} {reg}",
        "verified": False
    }


def show(label, value):
    print(f"{W}{label:<19}{N}: {C}{value}{N}")


def analyze():
    global CREDITS
    banner()

    print(Y + "ENTER NUMBER (COUNTRY CODE OPTIONAL - +91 AUTO ADD)")
    print("Example: 7209101285  ya  +91 76898 51448" + N)
    print_line(42, M)

    raw = input_with_line(G + "TARGET NUMBER: " + N)

    try:
        spinner("PARSING NUMBER FORMAT", 0.7)
        number = clean_and_parse(raw)

        if not phonenumbers.is_possible_number(number):
            print(R + "\n[!] INVALID NUMBER FORMAT!" + N)
            input_with_line(Y + "PRESS ENTER TO CONTINUE..." + N)
            return

        spinner("VERIFYING KYC & TELECOM METADATA", 1.1)
        progress_bar(0.7)

        valid = phonenumbers.is_valid_number(number)

        international = phonenumbers.format_number(
            number,
            phonenumbers.PhoneNumberFormat.INTERNATIONAL
        )
        national = phonenumbers.format_number(
            number,
            phonenumbers.PhoneNumberFormat.NATIONAL
        )

        national_digits = re.sub(r"\D", "", national)
        if len(national_digits) > 10:
            national_digits = national_digits[-10:]

        region = geocoder.description_for_number(number, "en") or "UNAVAILABLE"
        operator = carrier.name_for_number(number, "en") or "UNAVAILABLE"
        zones = timezone.time_zones_for_number(number)
        zone = ", ".join(zones) if zones else "UNAVAILABLE"
        number_type = get_type(number)

        record = fetch_authorized_kyc(national_digits, operator, region)

        if CREDITS > 0:
            CREDITS -= 1

        now_str = datetime.now().strftime("%d %b %Y %I:%M %p")

        clear()
        # ---------------- MOBILE NUMBER INFO FORMAT ----------------
        print_line(20, M, delay=0.001)
        type_print(C + "📋 MOBILE NUMBER INFO" + N, 0.008)
        print_line(20, M, delay=0.001)
        type_print(f"{W}🕐 {now_str}{N}", 0.006)
        type_print(f"{W}📱 NUMBER: {C}{record['mobile']}{N}", 0.006)
        type_print(f"{W}📊 TOTAL RECORDS: {G}1{N}", 0.006)
        print_line(20, M, delay=0.001)

        status_color = G if record["verified"] else Y
        type_print(status_color + "👤 RECORD 1/1" + N, 0.008)
        type_print(f"├👤 {W}NAME:{N} {status_color}{record['name']}{N}", 0.006)
        type_print(f"├😊 {W}FATHER:{N} {C}{record['father']}{N}", 0.006)
        type_print(f"├📱 {W}MOBILE:{N} {C}{record['mobile']}{N}", 0.006)
        type_print(f"├📞 {W}ALT NUMBER:{N} {C}{record['alt']}{N}", 0.006)
        type_print(f"├🏠 {W}ADDRESS:{N} {W}{record['address']}{N}", 0.006)
        type_print(f"├📡 {W}CIRCLE:{N} {M}{record['circle']}{N}", 0.006)

        print()
        print_line(20, M, delay=0.001)
        type_print(f"{Y}💰 CREDITS LEFT: {G}{CREDITS}{N}", 0.006)
        type_print(f"{Y}👑 BOT MADE BY : {C}@Anony_bots{N}", 0.006)
        type_print(f"{Y}📄 PART 1 / 1{N}", 0.006)
        print_line(20, M, delay=0.001)

        # ---------------- NUMBER ANALYSIS REPORT ----------------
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

        print(Y + "\nPRIVACY & VERIFICATION" + N)
        show("Registered Owner", "VERIFIED" if record["verified"] else "NOT VERIFIED")
        show("Father Name", record["father"])
        show("Aadhaar Links", "VERIFIED VIA API" if record["verified"] else "AUTHORIZED API REQUIRED")
        show("Home Address", record["address"])
        show("Personal Email", "NOT VERIFIED")

        print()
        print(Y + "IMPORTANT INFORMATION" + N)
        print(W + "Country/region is numbering metadata.")
        print("Timezone is not live device location.")
        print("Carrier metadata may be outdated.")
        print("Private KYC/Aadhaar details require authorized API consent." + N)

        report = [
            "BROKEN NADEEM PHONE INFO PRO V2",
            "Generated: " + datetime.now().isoformat(),
            "",
            f"Mobile: {record['mobile']}",
            f"Name: {record['name']}",
            f"Father: {record['father']}",
            f"Alt Number: {record['alt']}",
            f"Address: {record['address']}",
            f"Circle: {record['circle']}",
            "",
            *[f"{k}: {v}" for k, v in data],
            f"Credits Left: {CREDITS}",
            "Bot Made By: @Anony_bots"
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
