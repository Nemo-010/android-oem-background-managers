"""Find the smallest build of each component across the archive.

A component's size varies between builds. Since a response is cut at ~24 KB, the
only way to obtain a big component is to find a build where it is small enough,
so this surveys sizes across a family's dumps and extracts anything that fits.
"""
import sys, os, json, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe, extract

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
CAP = 24600

TARGETS = {
    "coloros": [("hans freezer binary", ["system_ext/bin/hans", "vendor/bin/hans",
                                         "system/bin/hans"]),
                ("Athena process cleaner", ["system_ext/app/Athena/Athena.apk",
                                            "system/app/Athena/Athena.apk"]),
                ("Battery (per-app background)", ["system_ext/app/Battery/Battery.apk"]),
                ("Oplus power save mode", ["system_ext/app/PowerSaveMode/PowerSaveMode.apk"]),
                ("Thermal daemon", ["system_ext/bin/thermald", "vendor/bin/thermald"])],
    "hyperos": [("PowerKeeper", ["system_ext/app/PowerKeeper/PowerKeeper.apk",
                                 "system/app/PowerKeeper/PowerKeeper.apk",
                                 "system/system/app/PowerKeeper/PowerKeeper.apk"]),
                ("Power save mode", ["system_ext/app/PowerSaveMode/PowerSaveMode.apk"]),
                ("MIUI security add-on", ["product/app/MIUISecurityAdd/MIUISecurityAdd.apk"])],
    "oneui": [("Device Care (lool)", ["system/system/priv-app/SmartManager_v6/SmartManager_v6.apk",
                                      "system/system/app/SmartManager_v6/SmartManager_v6.apk",
                                      "system/system/app/SmartManager_v6_DeviceSecurity/SmartManager_v6_DeviceSecurity.apk"]),
              ("Device Health Manager", ["system/system/priv-app/SamsungDeviceHealthManagerService/SamsungDeviceHealthManagerService.apk"]),
              ("Power saving mode", ["system/system/app/PowerSaveMode/PowerSaveMode.apk",
                                     "system_ext/app/PowerSaveMode/PowerSaveMode.apk"])],
    "magicos": [("System manager", ["system/system/priv-app/HnSystemManager/HnSystemManager.apk"]),
                ("iAware", ["system/system/app/HnIAware/HnIAware.apk"]),
                ("PowerGenie", ["system/system/app/PowerGenie/PowerGenie.apk"])],
    "emui": [("System manager", ["system/system/priv-app/HwSystemManager/HwSystemManager.apk"]),
             ("iAware", ["system/system/app/HwIAware/HwIAware.apk"]),
             ("PowerGenie", ["system/system/app/PowerGenie/PowerGenie.apk"])],
    "funtouch": [("i Manager", ["system/system/app/IManager/IManager.apk",
                                "system/app/IManager/IManager.apk"]),
                 ("Power effect manager", ["system/system/app/PowerEffectManager/PowerEffectManager.apk",
                                           "system/app/PowerEffectManager/PowerEffectManager.apk"]),
                 ("Super power save", ["system/system/app/SuperPowerSave/SuperPowerSave.apk",
                                       "system/app/SuperPowerSave/SuperPowerSave.apk"]),
                 ("iQOO secure", ["system/system/app/IqooSecure/IqooSecure.apk",
                                  "system/app/IqooSecure/IqooSecure.apk"]),
                 ("Power save mode", ["system_ext/app/PowerSaveMode/PowerSaveMode.apk",
                                      "system/system/app/PowerSaveMode/PowerSaveMode.apk"])],
    "flyme": [("Meizu security", ["system/system/app/MzSecurity/MzSecurity.apk",
                                  "system/app/MzSecurity/MzSecurity.apk"]),
              ("Power save mode home", ["system/system/priv-app/PowerSaveModeHome/PowerSaveModeHome.apk",
                                        "system/priv-app/PowerSaveModeHome/PowerSaveModeHome.apk"])],
    "hios": [("Phone Master", ["system/system/app/PhoneMaster/PhoneMaster.apk",
                               "system/app/PhoneMaster/PhoneMaster.apk",
                               "product/app/PhoneMaster/PhoneMaster.apk"])],
    "zenui": [("Mobile Manager", ["system/system/priv-app/AsusMobileManager/AsusMobileManager.apk",
                                  "system/priv-app/AsusMobileManager/AsusMobileManager.apk",
                                  "system/system/app/MobileManager/MobileManager.apk"])],
    "myos": [("Power save mode", ["system/system/priv-app/PowerSaveMode_ZTE/PowerSaveMode_ZTE.apk"])],
    "myux": [("MotoCare", ["system_ext/priv-app/MotoCare/MotoCare.apk"])],
}


def survey(family, vendor, repos):
    """[(component, path, size, repo, ref)] across a vendor's dumps."""
    out = []
    for repo, rec in repos.items():
        ref = rec.get("ref")
        if not ref:
            continue
        for comp, paths in TARGETS.get(family, []):
            for p in paths:
                sz = probe.size_of(vendor, repo, p, ref)
                if sz["status"] == 200 and sz["length"]:
                    out.append((comp, p, sz["length"], repo, ref,
                                rec.get("android")))
    return out


def main():
    builds = json.load(open(os.path.join(ROOT, "data", "builds.json")))
    families = sys.argv[1:] or list(TARGETS)
    FAM_VENDORS = {
        "coloros": ["oppo", "oneplus", "realme", "oplus"],
        "hyperos": ["xiaomi", "redmi", "poco"],
        "oneui": ["samsung"], "magicos": ["honor"], "emui": ["huawei"],
        "funtouch": ["vivo", "iqoo"], "flyme": ["meizu"], "hios": ["tecno", "infinix", "itel"],
        "zenui": ["asus"], "myos": ["nubia"], "myux": ["motorola"],
    }
    results = []
    for fam in families:
        rows = []
        for v in FAM_VENDORS.get(fam, []):
            rows += survey(fam, v, builds.get(v, {}))
        rows.sort(key=lambda r: r[2])
        print(f"== {fam}")
        seen = set()
        for comp, p, size, repo, ref, android in rows:
            key = (comp, p)
            if key in seen:
                continue
            seen.add(key)
            best = [r for r in rows if r[0] == comp and r[1] == p][:3]
            print(f"   {comp:26} {p.split('/')[-1][:34]:36} "
                  f"min={size:9} fits={size <= CAP}  e.g. {best[0][3]}")
            results.append({"family": fam, "component": comp, "path": p,
                            "size": size, "fits": size <= CAP,
                            "repo": best[0][3], "ref": best[0][4],
                            "android": best[0][5]})
    json.dump(results, open(os.path.join(ROOT, "data", "sizes.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
