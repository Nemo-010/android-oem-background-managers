"""One-off: find the real APK folder names for a family on one device, so the
probe list for every other device of that family is right instead of guessed."""
import sys, os, json, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe

CANDIDATES = """SmartManager_v6 SmartManager_v7 SmartManager_v8 SmartManager_v10 SmartManager
SmartManagerCN Sdhms DeviceCare SecDeviceCare SamsungPowerWizard DigitalWellbeing
OplusAthena Athena OplusBattery Battery OplusGuardElf GuardElf OplusHans Hans PowerKeeper
OplusPowerKeeper OplusBatterySaver OplusThermal OplusCleaner OplusSecure OplusSafeCenter
SecurityCenter MiuiSecurityCenter PowerSaveMode MiuiPowerKeeper MiuiSecurity MIUISecurityCenter
PowerGenie HwPowerGenie SystemManager HwSystemManager HnSystemManager PhoneManager
HwPhoneManager PowerManagerService Iaware Abe ABE PowerAbe Imanager IManager Secure
PermissionManager VivoPermissionManager VivoPowerManager PhoneMaster TranssionPhoneMaster
PowerMaster MobileManager AsusMobileManager AsusPowerMaster Safe MeizuSafe FlymeSafe
MotoPower MotoCare MotoSecure ZuiPower LenovoPower ZuiSafe NubiaPower RedMagicPower ZtePower
HmdPower NokiaPower HmdDeviceCare SomcPower PowerSave NothingPower NothingBattery NothingCare
LGPower LGSaveMode LGBattery OplusAppPlatform OplusExSystemService""".split()


def run(dev, cands=CANDIDATES):
    vendor, repo, ref = dev["vendor"], dev["repo"], dev["ref"]
    bs, _ = probe.bases(vendor, repo, ref)
    hits = []
    for base in bs:
        for d in ("priv-app", "app", "del-app"):
            for c in cands:
                st, inner, _ = probe.index(vendor, repo, f"{base}/{d}/{c}", ref)
                if st == 200 and inner:
                    hits.append((f"{base}/{d}/{c}", inner))
    return hits


if __name__ == "__main__":
    sel = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                      "..", "data", "selection.json")))
    fams = sys.argv[1:] or [f["id"] for f in sel]
    for fam in sel:
        if fam["id"] not in fams or not fam["devices"]:
            continue
        dev = fam["devices"][0]
        print(f"== {fam['id']} {dev['vendor']}/{dev['repo']}", flush=True)
        for path, inner in run(dev):
            print("   ", path, inner[:4], flush=True)
