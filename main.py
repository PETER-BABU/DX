
import phonenumbers
from phonenumbers import geocoder, carrier, timezone
import os
import re
from datetime import datetime

R = "\033[1;31m"
G = "\033[1;32m"
Y = "\033[1;33m"
B = "\033[1;34m"
C = "\033[1;36m"
W = "\033[1;37m"
M = "\033[1;35m"
N = "\033[0m"

def banner():
    os.system("clear")
    print(C + """
╔══════════════════════════════════════╗
║                                      ║
║       BROKEN NADEEM                  ║
║          PHONE INFO PRO              ║
║                                      ║
║       ADVANCED NUMBER ANALYZER       ║
║                                      ║
╚══════════════════════════════════════╝
""" + N)

def line():
    print(B + "━" * 42 + N)

def show(label, value):
    print(f"{W}{label:<19}{N}: {C}{value}{N}")

def analyze_number():
    banner()

    print(Y + "[+] ENTER PHONE NUMBER WITH COUNTRY CODE" + N)
    print(Y + "[+] Example: +919876543210" + N)
    line()

    number = input(G + "📱 TARGET NUMBER: " + N).strip()

    try:
        parsed = phonenumbers.parse(number, None)

        if not phonenumbers.is_possible_number(parsed):
            print(R + "\n[!] Invalid or impossible number." + N)
            return

        valid = phonenumbers.is_valid_number(parsed)

        banner()
        print(G + "          NUMBER ANALYSIS REPORT" + N)
        line()

        show("Phone Number", phonenumbers.format_number(
            parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL
        ))

        show("Country Code", "+" + str(parsed.country_code))
        show("National No.", str(parsed.national_number))
        show("Valid Number", "YES" if valid else "NOT CONFIRMED")
        show("Possible", "YES")
        show("Country", geocoder.description_for_number(
            parsed, "en"
        ) or "Unavailable")

        show("Carrier Metadata", carrier.name_for_number(
            parsed, "en"
        ) or "Unavailable")

        zones = timezone.time_zones_for_number(parsed)
        show("Timezone", ", ".join(zones) if zones else "Unavailable")

        show("Number Type", str(
            phonenumbers.number_type(parsed)
        ))

        line()

        print(Y + "\n[!] PRIVACY INFORMATION" + N)
        print(W + "Owner name       : Not publicly verified")
        print("Father name      : Not available")
        print("Aadhaar links    : Not accessible")
        print("Private address  : Not available")
        print("Personal email   : Not available" + N)

        report = f"""
BROKEN NADEEM PHONE INFO PRO
Generated: {datetime.now()}

Number: {phonenumbers.format_number(
    parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL
)}
Country Code: +{parsed.country_code}
Country: {geocoder.description_for_number(parsed, 'en')}
Carrier Metadata: {carrier.name_for_number(parsed, 'en')}
Timezone: {', '.join(zones)}
Valid: {valid}

Private owner information was not retrieved.
"""

        with open("phone_report.txt", "w", encoding="utf-8") as f:
            f.write(report)

        print(G + "\n[✓] REPORT SAVED: phone_report.txt" + N)

    except phonenumbers.NumberParseException as e:
        print(R + f"\n[!] Number error: {e}" + N)

    input(Y + "\nPress ENTER to continue..." + N)

def main():
    while True:
        banner()
        print(G + "[1] PHONE NUMBER ANALYZER")
        print("[2] EXIT" + N)
        line()

        choice = input(Y + "SELECT OPTION: " + N)

        if choice == "1":
            analyze_number()
        elif choice == "2":
            print(G + "\nGOODBYE!" + N)
            break
        else:
            print(R + "Invalid option!" + N)
            input("Press ENTER...")

if __name__ == "__main__":
    main()
