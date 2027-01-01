
import os
from datetime import datetime
import phonenumbers
from phonenumbers import (
    geocoder,
    carrier,
    timezone,
    PhoneNumberType
)

R = "\033[1;31m"
G = "\033[1;32m"
Y = "\033[1;33m"
C = "\033[1;36m"
M = "\033[1;35m"
W = "\033[1;37m"
N = "\033[0m"

def clear():
    os.system("clear")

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

def line():
    print(M + "━" * 42 + N)

def show(label, value):
    print(f"{W}{label:<19}{N}: {C}{value}{N}")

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

def analyze():
    banner()

    print(Y + "ENTER NUMBER WITH COUNTRY CODE")
    print("Example: +919876543210" + N)
    line()

    raw = input(G + "TARGET NUMBER: " + N).strip()

    try:
        number = phonenumbers.parse(raw, None)

        if not phonenumbers.is_possible_number(number):
            print(R + "\nINVALID NUMBER FORMAT!" + N)
            return

        valid = phonenumbers.is_valid_number(number)

        international = phonenumbers.format_number(
            number,
            phonenumbers.PhoneNumberFormat.INTERNATIONAL
        )

        national = phonenumbers.format_number(
            number,
            phonenumbers.PhoneNumberFormat.NATIONAL
        )

        region = geocoder.description_for_number(
            number, "en"
        ) or "UNAVAILABLE"

        operator = carrier.name_for_number(
            number, "en"
        ) or "UNAVAILABLE"

        zones = timezone.time_zones_for_number(number)
        zone = ", ".join(zones) if zones else "UNAVAILABLE"

        number_type = get_type(number)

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

        banner()
        print(G + "         NUMBER ANALYSIS REPORT" + N)
        line()

        for label, value in data:
            show(label, value)

        line()

        print(Y + "\nPRIVACY & VERIFICATION" + N)

        show("Registered Owner", "NOT VERIFIED")
        show("Father Name", "NOT AVAILABLE")
        show("Aadhaar Links", "NOT ACCESSIBLE")
        show("Home Address", "NOT VERIFIED")
        show("Personal Email", "NOT VERIFIED")

        print()
        print(Y + "IMPORTANT INFORMATION" + N)
        print(W + "Country/region is numbering metadata.")
        print("Timezone is not live device location.")
        print("Carrier metadata may be outdated.")
        print("Owner identity is not established." + N)

        report = [
            "BROKEN NADEEM PHONE INFO PRO V2",
            "Generated: " + datetime.now().isoformat(),
            "",
            *[f"{k}: {v}" for k, v in data],
            "",
            "Owner identity: NOT VERIFIED",
            "Private information: NOT ACCESSED"
        ]

        with open("phone_report.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(report))

        print(G + "\n[+] REPORT SAVED SUCCESSFULLY" + N)
        print(C + "FILE: phone_report.txt" + N)

    except phonenumbers.NumberParseException as e:
        print(R + f"\nNUMBER ERROR: {e}" + N)

    input(Y + "\nPRESS ENTER TO CONTINUE..." + N)

def main():
    while True:
        banner()

        print(G + "[1] ANALYZE PHONE NUMBER")
        print("[2] EXIT" + N)
        line()

        choice = input(Y + "SELECT OPTION: " + N)

        if choice == "1":
            analyze()
        elif choice == "2":
            break
        else:
            print(R + "INVALID OPTION!" + N)
            input("ENTER TO CONTINUE...")

if __name__ == "__main__":
    main()
