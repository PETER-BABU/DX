import json
import os
import re
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo
import phonenumbers
from phonenumbers import geocoder, carrier, timezone, PhoneNumberType
import requests

# =========================================================
# AUTHORIZED KYC / VERIFICATION API CONFIG
# Set env vars: KYC_API_URL, KYC_API_KEY, KYC_API_TIMEOUT
# =========================================================
API_URL = os.getenv("KYC_API_URL", "").strip()
API_KEY = os.getenv("KYC_API_KEY", "").strip()
API_TIMEOUT = int(os.getenv("KYC_API_TIMEOUT", "10"))

STATE_FILE = "phone_info_state.json"
HISTORY_FILE = "scan_history.jsonl"
REPORTS_DIR = "reports"

# Colors
R = "\033[1;31m"
G = "\033[1;32m"
Y = "\033[1;33m"
C = "\033[1;36m"
M = "\033[1;35m"
W = "\033[1;37m"
DIM = "\033[2m"
N = "\033[0m"

DEFAULT_CREDITS = 29


def load_credits() -> int:
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                val = data.get("credits", DEFAULT_CREDITS)
                if isinstance(val, int) and val >= 0:
                    return val
        except Exception:
            pass
    return DEFAULT_CREDITS


def save_credits(credits: int) -> None:
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump({"credits": credits}, f)
    except Exception:
        pass


def load_history() -> list[dict]:
    if not os.path.exists(HISTORY_FILE):
        return []
    entries = []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    entries.append(json.loads(line))
    except Exception:
        pass
    return entries


def append_history(entry: dict) -> None:
    try:
        with open(HISTORY_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception:
        pass


CREDITS = load_credits()


def clear():
    os.system("clear" if os.name != "nt" else "cls")


def print_line(length=44, color=M):
    print(color + ("─" * length) + N)


def spinner(text="SCANNING", duration=0.55):
    frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    end_time = time.time() + duration
    i = 0
    while time.time() < end_time:
        sys.stdout.write(f"\r{Y}[{frames[i % len(frames)]}] {text}...{N}")
        sys.stdout.flush()
        time.sleep(0.07)
        i += 1
    sys.stdout.write(f"\r{G}[✓] {text}{N}        \n")


def input_with_line(prompt):
    val = input(prompt).strip()
    print_line(24, C)
    return val


def banner():
    clear()
    api_badge = f"{G}API: CONNECTED{N}" if (API_URL and API_KEY) else f"{Y}API: METADATA-ONLY{N}"
    print(C + """
╔══════════════════════════════════════════╗
║           BROKEN NADEEM • INTEL          ║
║         PHONE INFO PRO  v2.2             ║
╚══════════════════════════════════════════╝""" + N)
    print(f"  {DIM}Credits:{N} {G}{CREDITS}{N}   │   {api_badge}")
    print_line(44, M)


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
        PhoneNumberType.VOICEMAIL: "VOICEMAIL",
    }
    return types.get(phonenumbers.number_type(number), "UNKNOWN")


def clean_and_parse(raw):
    cleaned = re.sub(r"[\s\-\(\)\.]", "", raw or "")
    if not cleaned:
        raise phonenumbers.NumberParseException(
            phonenumbers.NumberParseException.NOT_A_NUMBER,
            "Empty number",
        )

    if not cleaned.startswith("+"):
        digits_only = re.sub(r"\D", "", cleaned)
        if not digits_only:
            raise phonenumbers.NumberParseException(
                phonenumbers.NumberParseException.NOT_A_NUMBER,
                "No digits found",
            )
        if len(digits_only) == 10:
            cleaned = "+91" + digits_only
        elif len(digits_only) == 11 and digits_only.startswith("0"):
            cleaned = "+91" + digits_only[1:]
        elif len(digits_only) == 12 and digits_only.startswith("91"):
            cleaned = "+" + digits_only
        else:
            cleaned = "+" + digits_only

    return phonenumbers.parse(cleaned, "IN")


def get_local_time(zones: list[str]) -> str:
    if not zones:
        return "UNAVAILABLE"
    try:
        tz = ZoneInfo(zones[0])
        return datetime.now(tz).strftime("%d %b %Y %I:%M %p")
    except Exception:
        return "UNAVAILABLE"


def fetch_authorized_kyc(e164_number: str, national_digits: str, operator: str, region: str) -> dict:
    op = operator.upper() if operator and operator != "UNAVAILABLE" else "UNKNOWN"
    reg = region.upper() if region and region != "UNAVAILABLE" else "INDIA"
    location_text = reg if "INDIA" in reg else f"{reg}, INDIA"

    if not API_URL or not API_KEY:
        return {
            "verified": False,
            "status": "NOT_CONFIGURED",
            "latency_ms": None,
            "owner_name": "RESTRICTED (NO API KEY)",
            "father_name": "RESTRICTED",
            "alt_number": "N/A",
            "address": f"Metadata only: {location_text}",
            "circle": f"{op} • {reg}",
        }

    start = time.perf_counter()
    try:
        resp = requests.post(
            API_URL,
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json",
            },
            json={"e164": e164_number, "mobile": national_digits},
            timeout=API_TIMEOUT,
        )
        latency_ms = round((time.perf_counter() - start) * 1000)

        if resp.status_code == 200:
            data = resp.json() if resp.content else {}
            return {
                "verified": True,
                "status": "VERIFIED",
                "latency_ms": latency_ms,
                "owner_name": data.get("name", "NOT PROVIDED"),
                "father_name": data.get("father_name", data.get("father", "NOT PROVIDED")),
                "alt_number": data.get("alt_number", data.get("alt", "N/A")),
                "address": data.get("address", "NOT PROVIDED"),
                "circle": data.get("circle", f"{op} • {reg}"),
            }

        return {
            "verified": False,
            "status": f"HTTP_{resp.status_code}",
            "latency_ms": latency_ms,
            "owner_name": "UNVERIFIED",
            "father_name": "UNVERIFIED",
            "alt_number": "N/A",
            "address": f"Metadata only: {location_text}",
            "circle": f"{op} • {reg}",
        }
    except requests.Timeout:
        return {
            "verified": False,
            "status": "TIMEOUT",
            "latency_ms": API_TIMEOUT * 1000,
            "owner_name": "UNVERIFIED",
            "father_name": "UNVERIFIED",
            "alt_number": "N/A",
            "address": f"Metadata only: {location_text}",
            "circle": f"{op} • {reg}",
        }
    except Exception:
        return {
            "verified": False,
            "status": "REQUEST_FAILED",
            "latency_ms": None,
            "owner_name": "UNVERIFIED",
            "father_name": "UNVERIFIED",
            "alt_number": "N/A",
            "address": f"Metadata only: {location_text}",
            "circle": f"{op} • {reg}",
        }


def show(label, value, color=C):
    print(f"  {W}{label:<18}{N}: {color}{value}{N}")


def build_report(raw_input: str) -> dict:
    number = clean_and_parse(raw_input)
    possible = phonenumbers.is_possible_number(number)
    valid = phonenumbers.is_valid_number(number) if possible else False

    e164 = phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.E164)
    international = phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.INTERNATIONAL)
    national = phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.NATIONAL)

    national_digits = re.sub(r"\D", "", national)
    if len(national_digits) > 10:
        national_digits = national_digits[-10:]

    region = geocoder.description_for_number(number, "en") or "UNAVAILABLE"
    operator = carrier.name_for_number(number, "en") or "UNAVAILABLE"
    zones = list(timezone.time_zones_for_number(number))
    zone_str = ", ".join(zones) if zones else "UNAVAILABLE"
    local_time = get_local_time(zones)
    num_type = get_type(number)

    kyc = fetch_authorized_kyc(e164, national_digits, operator, region)

    return {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "raw": raw_input,
        "e164": e164,
        "international": international,
        "national": national,
        "national_digits": national_digits,
        "country_code": f"+{number.country_code}",
        "region": region,
        "possible": possible,
        "valid": valid,
        "type": num_type,
        "operator": operator,
        "timezone": zone_str,
        "local_time": local_time,
        "extension": number.extension or "NONE",
        "kyc": kyc,
    }


def save_report_file(report: dict) -> str:
    os.makedirs(REPORTS_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_num = re.sub(r"\D", "", report["e164"]) or "unknown"
    path = os.path.join(REPORTS_DIR, f"phone_report_{safe_num}_{stamp}.txt")

    kyc = report["kyc"]
    lines = [
        "BROKEN NADEEM PHONE INFO PRO v2.2",
        f"Generated : {report['timestamp']}",
        f"Target    : {report['e164']}",
        f"Valid     : {'YES' if report['valid'] else 'NO'}",
        f"Type      : {report['type']}",
        f"Region    : {report['region']}",
        f"Carrier   : {report['operator']}",
        f"Timezone  : {report['timezone']} ({report['local_time']})",
        f"API Status: {kyc['status']} (latency={kyc['latency_ms']}ms)",
        f"Owner     : {kyc['owner_name']}",
        f"Address   : {kyc['address']}",
    ]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path


def analyze_single():
    global CREDITS
    banner()
    print(Y + "Enter phone number (auto +91 if 10-digit)" + N)
    raw = input_with_line(G + "TARGET NUMBER: " + N)

    try:
        spinner("PARSING & VALIDATING NUMBER", 0.45)
        report = build_report(raw)

        if not report["possible"]:
            print(R + "\n[!] Number length/format is not possible." + N)
            input_with_line(Y + "Press ENTER to continue..." + N)
            return

        spinner("QUERYING TELECOM & KYC ENDPOINT", 0.7)

        history = load_history()
        seen_before = any(h.get("e164") == report["e164"] for h in history)

        if CREDITS > 0:
            CREDITS -= 1
            save_credits(CREDITS)

        append_history({
            "timestamp": report["timestamp"],
            "e164": report["e164"],
            "valid": report["valid"],
            "operator": report["operator"],
            "api_status": report["kyc"]["status"],
        })

        report_path = save_report_file(report)

        clear()
        print_line(44, M)
        print(C + "  MOBILE NUMBER INTELLIGENCE REPORT" + N)
        if seen_before:
            print(Y + "  [i] Previously scanned number (history match)" + N)
        print_line(44, M)

        show("E.164", report["e164"], G)
        show("International", report["international"])
        show("National", report["national"])
        show("Country Code", report["country_code"])
        show("Region", report["region"])
        show("Valid", "YES" if report["valid"] else "UNCONFIRMED", G if report["valid"] else Y)
        show("Number Type", report["type"])
        show("Carrier", report["operator"])
        show("Timezone", report["timezone"])
        show("Local Time", report["local_time"])
        show("Extension", report["extension"])

        print_line(44, M)
        kyc = report["kyc"]
        latency_txt = f"{kyc['latency_ms']} ms" if kyc["latency_ms"] is not None else "N/A"
        print(Y + "  KYC / VERIFICATION STATUS" + N)
        show("API Status", kyc["status"], G if kyc["verified"] else Y)
        show("Latency", latency_txt)
        show("Owner", kyc["owner_name"], G if kyc["verified"] else W)
        show("Circle", kyc["circle"], M)
        show("Address", kyc["address"], W)

        print_line(44, M)
        print(f"  {G}[✓] Saved:{N} {report_path}")
        print(f"  {Y}Credits left:{N} {G}{CREDITS}{N}")

    except phonenumbers.NumberParseException as e:
        print(R + f"\n[!] Parse error: {e}" + N)

    input_with_line(Y + "\nPress ENTER to continue..." + N)


def batch_scan():
    banner()
    print(Y + "Enter comma-separated numbers (e.g. 7209101285, +919876543210)" + N)
    raw_list = input_with_line(G + "NUMBERS: " + N)
    items = [x.strip() for x in raw_list.split(",") if x.strip()]
    if not items:
        print(R + "No numbers provided." + N)
        input_with_line("Press ENTER...")
        return

    print()
    for item in items:
        try:
            r = build_report(item)
            status = "VALID" if r["valid"] else "CHECK"
            print(f"  {G if r['valid'] else Y}[{status}]{N} {r['e164']:<16} {r['operator']:<16} {r['region']}")
        except Exception as e:
            print(f"  {R}[ERR]{N}   {item:<16} {e}")

    input_with_line(Y + "\nPress ENTER to continue..." + N)


def show_history():
    banner()
    entries = load_history()[-15:]
    if not entries:
        print(Y + "  No scan history yet." + N)
    else:
        print(C + "  LAST 15 SCANS" + N)
        print_line(44, M)
        for e in reversed(entries):
            print(f"  {DIM}{e.get('timestamp','')}{N}  {G}{e.get('e164','')}{N}  {e.get('operator','')}  [{e.get('api_status','')}]")
    input_with_line(Y + "\nPress ENTER to continue..." + N)


def main():
    while True:
        banner()
        print(G + "  [1] Analyze single number")
        print("  [2] Batch scan (comma-separated)")
        print("  [3] View scan history")
        print("  [4] Exit" + N)
        print_line(44, M)

        choice = input_with_line(Y + "SELECT OPTION: " + N)
        if choice == "1":
            analyze_single()
        elif choice == "2":
            batch_scan()
        elif choice == "3":
            show_history()
        elif choice == "4":
            print(G + "Exiting..." + N)
            break
        else:
            print(R + "Invalid option." + N)
            input_with_line("Press ENTER...")


if __name__ == "__main__":
    main()
