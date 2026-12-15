#!/usr/bin/python
# -*- coding: UTF-8 -*-

import os
import sys
import string
import random
import json
import re
import argparse
import math
from pathlib import Path

from utils.decorators import MessageDecorator

# Windows consoles/pipes default to cp1252, which cannot encode the banner
# or decorator glyphs; force UTF-8 (lossy) before anything is printed.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError, ValueError):
        pass

try:
    from colorama import Fore, Style
except ImportError as exc:
    dependency = getattr(exc, "name", None) or "a required package"
    raise SystemExit(
        f"Missing dependency: {dependency}.\n"
        f"Install project dependencies with: "
        f'"{sys.executable}" -m pip install -r requirements.txt'
    ) from exc


BASE_DIR = Path(__file__).resolve().parent

def readisdc():
    data_file = BASE_DIR / "isdcodes.json"
    try:
        with data_file.open(encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError("Unable to load local country data: " + str(exc)) from exc


def run_self_check():
    """Validate local runtime data and confirm network dispatch stays disabled."""
    country_data = readisdc()
    if not isinstance(country_data.get("isdcodes"), dict):
        raise RuntimeError("isdcodes.json has an invalid schema: expected an 'isdcodes' object")

    provider_path = BASE_DIR / "apidata.json"
    try:
        with provider_path.open(encoding="utf-8") as stream:
            provider_data = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError("Unable to load local provider data: " + str(exc)) from exc
    if not isinstance(provider_data, dict):
        raise RuntimeError("apidata.json has an invalid schema: expected a JSON object")

    from utils.provider import APIProvider
    provider = APIProvider("880", "0000000", "sms")
    try:
        provider.request()
    except RuntimeError as exc:
        if "disabled" not in str(exc).lower():
            raise
    else:
        raise RuntimeError("Network dispatch guard is not active")

    print("Environment check: OK")
    print("Country data: OK")
    print("Provider data: OK")
    print("Network dispatch: disabled (expected)")
    return True


def get_version():
    try:
        return (BASE_DIR / ".version").read_text(encoding="utf-8").strip()
    except OSError:
        return '1.0'


def clr():
    if os.name == "nt":
        os.system("cls")
    else:
        os.system("clear")


def bann_text():
    clr()
    logo = """
   ████████ █████                 ██
   ▒▒▒██▒▒▒ ██▒▒██                ██
      ██    ██  ██        ██   ██ ██
      ██    █████▒  ████  ███ ███ █████
      ██    ██▒▒██ ██  ██ ██▒█▒██ ██▒▒██
      ██    ██  ██ ██  ██ ██ ▒ ██ ██  ██
      ██    █████▒ ▒████▒ ██   ██ █████▒
      ▒▒    ▒▒▒▒▒   ▒▒▒▒  ▒▒   ▒▒ ▒▒▒▒▒
                                         """
    if ASCII_MODE:
        logo = ""
    version = "Version: "+__VERSION__
    contributors = "Contributors: "+" ".join(__CONTRIBUTORS__)
    print(random.choice(ALL_COLORS) + logo + RESET_ALL)
    mesgdcrt.SuccessMessage(version)
    mesgdcrt.SectionMessage(contributors)
    print()


def check_intr():
    # Disabled in this maintenance fork: no network probe is performed.
    return


def format_phone(num):
    num = [n for n in num if n in string.digits]
    return ''.join(num).strip()


def do_zip_update():
    mesgdcrt.WarningMessage("Remote self-update is disabled in this maintenance fork.")
    return


def do_git_update():
    mesgdcrt.WarningMessage("Remote self-update is disabled in this maintenance fork.")
    return


def update():
    mesgdcrt.WarningMessage("Remote self-update is disabled in this maintenance fork.")
    return


def check_for_updates():
    return


def notifyen():
    return


def get_phone_info():
    while True:
        target = ""
        cc = input(mesgdcrt.CommandMessage(
            "Enter your country code (Without +): "))
        cc = format_phone(cc)
        if not country_codes.get(cc, False):
            mesgdcrt.WarningMessage(
                "The country code ({cc}) that you have entered"
                " is invalid or unsupported".format(cc=cc))
            continue
        target = input(mesgdcrt.CommandMessage(
            "Enter the target number: +" + cc + " "))
        target = format_phone(target)
        if ((len(target) <= 6) or (len(target) >= 12)):
            mesgdcrt.WarningMessage(
                "The phone number ({target})".format(target=target) +
                "that you have entered is invalid")
            continue
        return (cc, target)


def get_mail_info():
    mail_regex = r'^[a-z0-9]+[\._]?[a-z0-9]+[@]\w+[.]\w{2,3}$'
    while True:
        target = input(mesgdcrt.CommandMessage("Enter target mail: "))
        if not re.search(mail_regex, target, re.IGNORECASE):
            mesgdcrt.WarningMessage(
                "The mail ({target})".format(target=target) +
                " that you have entered is invalid")
            continue
        return target


def pretty_print(cc, target, success, failed):
    requested = success+failed
    mesgdcrt.SectionMessage("Bombing is in progress - Please be patient")
    mesgdcrt.GeneralMessage(
        "Please stay connected to the internet during bombing")
    mesgdcrt.GeneralMessage("Target       : " + cc + " " + target)
    mesgdcrt.GeneralMessage("Sent         : " + str(requested))
    mesgdcrt.GeneralMessage("Successful   : " + str(success))
    mesgdcrt.GeneralMessage("Failed       : " + str(failed))
    mesgdcrt.WarningMessage(
        "This tool was made for fun and research purposes only")
    mesgdcrt.SuccessMessage("TBomb was created by SpeedX")


def workernode(mode, cc, target, count, delay, max_threads, prompt=True):
    """Local-only simulation; no network requests are made."""
    clr()
    mesgdcrt.SectionMessage("TBomb SAFE DRY-RUN")
    mesgdcrt.GeneralMessage("Mode          : " + mode.upper())
    mesgdcrt.GeneralMessage("Simulated jobs: " + str(count))
    mesgdcrt.GeneralMessage("Delay setting : " + str(delay) + " seconds (display only)")
    mesgdcrt.GeneralMessage("Workers       : " + str(max_threads) + " (display only)")
    mesgdcrt.WarningMessage("No real phone number or email address is used.")
    mesgdcrt.SuccessMessage("No SMS, calls, emails, or external API requests were sent.")
    if prompt:
        input(mesgdcrt.CommandMessage("Press [ENTER] to return"))
        bann_text()

def selectnode(mode="sms"):
    mode = mode.lower().strip()
    try:
        clr()
        bann_text()
        mesgdcrt.WarningMessage("SAFE DRY-RUN enforced; network features are disabled.")

        max_limit = {"sms": 500, "call": 15, "mail": 200}
        cc, target = "", ""
        if mode in ["sms", "call"]:
            cc, target = "000", "0000000"
        elif mode == "mail":
            target = "dry-run@example.invalid"
        else:
            raise KeyboardInterrupt

        limit = max_limit[mode]
        while True:
            try:
                message = ("Enter number of {type}".format(type=mode.upper()) +
                           " to send (Max {limit}): ".format(limit=limit))
                count = int(input(mesgdcrt.CommandMessage(message)).strip())
                if count < 1:
                    raise ValueError("job count must be at least 1")
                if count > limit:
                    mesgdcrt.WarningMessage("Requested count exceeds the mode limit.")
                    mesgdcrt.GeneralMessage(f"Capping the value to {limit}.")
                    count = limit
                delay = float(input(
                    mesgdcrt.CommandMessage("Enter delay time (in seconds): "))
                    .strip())
                if not math.isfinite(delay) or delay < 0:
                    raise ValueError("delay must be a finite, non-negative number")
                max_thread_limit = (count // 10) if (count // 10) > 0 else 1
                max_threads = int(input(
                    mesgdcrt.CommandMessage(
                        "Enter Number of Thread (Recommended: {max_limit}): "
                        .format(max_limit=max_thread_limit)))
                    .strip())
                if max_threads < 1:
                    max_threads = max_thread_limit
                if max_threads > count:
                    mesgdcrt.WarningMessage("Worker count cannot exceed job count; capping it.")
                    max_threads = count
                break
            except KeyboardInterrupt as ki:
                raise ki
            except ValueError as exc:
                mesgdcrt.FailureMessage("Invalid input: " + str(exc))
                print()

        workernode(mode, cc, target, count, delay, max_threads)
    except KeyboardInterrupt:
        mesgdcrt.WarningMessage("Received INTR call - Exiting...")
        sys.exit()


mesgdcrt = MessageDecorator("icon")
if sys.version_info[0] != 3:
    mesgdcrt.FailureMessage("TBomb will work only in Python v3")
    sys.exit()

try:
    country_codes = readisdc()["isdcodes"]
except Exception as exc:
    raise SystemExit("Unable to load local country data: " + str(exc)) from exc


__VERSION__ = get_version()
__CONTRIBUTORS__ = ['SpeedX', 't0xic0der', 'scpketer', 'Stefan']

ALL_COLORS = [Fore.GREEN, Fore.RED, Fore.YELLOW, Fore.BLUE,
              Fore.MAGENTA, Fore.CYAN, Fore.WHITE]
RESET_ALL = Style.RESET_ALL

ASCII_MODE = False
DEBUG_MODE = False

description = """TBomb - Your Friendly Spammer Application

TBomb can be used for many purposes which incudes -
\t Exposing the vulnerable APIs over Internet
\t Friendly Spamming
\t Testing Your Spam Detector and more ....

TBomb is not intented for malicious uses.
"""

parser = argparse.ArgumentParser(description=description,
                                 epilog='Coded by SpeedX !!!')
parser.add_argument("-sms", "--sms", action="store_true",
                    help="start TBomb with SMS Bomb mode")
parser.add_argument("-call", "--call", action="store_true",
                    help="start TBomb with CALL Bomb mode")
parser.add_argument("-mail", "--mail", action="store_true",
                    help="start TBomb with MAIL Bomb mode")
parser.add_argument("-ascii", "--ascii", action="store_true",
                    help="show only characters of standard ASCII set")
parser.add_argument("-u", "--update", action="store_true",
                    help="disabled in this safe maintenance fork")
parser.add_argument("--dry-run", action="store_true",
                    help="run the local-only simulation (all modes are dry-run)")
parser.add_argument("--check", action="store_true",
                    help="validate dependencies and local data without network access")
parser.add_argument("-c", "--contributors", action="store_true",
                    help="show current TBomb contributors")
parser.add_argument("-v", "--version", action="store_true",
                    help="show current TBomb version")


if __name__ == "__main__":
    args = parser.parse_args()
    if args.ascii:
        ASCII_MODE = True
        mesgdcrt = MessageDecorator("stat")
    if args.check:
        try:
            run_self_check()
        except Exception as exc:
            raise SystemExit("Environment check failed: " + str(exc)) from exc
    elif args.version:
        print("Version: ", __VERSION__)
    elif args.contributors:
        print("Contributors: ", " ".join(__CONTRIBUTORS__))
    elif args.update:
        mesgdcrt.WarningMessage("Remote self-update is disabled in this maintenance fork.")
    elif args.dry_run:
        dry_mode = "mail" if args.mail else "call" if args.call else "sms"
        if dry_mode == "mail":
            workernode(dry_mode, "", "dry-run@example.invalid",
                       count=1, delay=0, max_threads=1, prompt=False)
        else:
            workernode(dry_mode, "000", "0000000",
                       count=1, delay=0, max_threads=1, prompt=False)
    elif args.mail:
        selectnode(mode="mail")
    elif args.call:
        selectnode(mode="call")
    elif args.sms:
        selectnode(mode="sms")
    else:
        choice = ""
        avail_choice = {
            "1": "SMS",
            "2": "CALL",
            "3": "MAIL"
        }
        try:
            while (choice not in avail_choice):
                clr()
                bann_text()
                print("Available Options:\n")
                for key, value in avail_choice.items():
                    print("[ {key} ] {value} BOMB".format(key=key,
                                                          value=value))
                print()
                choice = input(mesgdcrt.CommandMessage("Enter Choice : "))
            selectnode(mode=avail_choice[choice].lower())
        except KeyboardInterrupt:
            mesgdcrt.WarningMessage("Received INTR call - Exiting...")
            sys.exit()
    sys.exit()
