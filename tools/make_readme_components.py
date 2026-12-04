"""Append the 'components named in the brief' section to README.md."""
import csv, os, collections

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def rows():
    return list(csv.DictReader(open(os.path.join(ROOT, "csv", "all-oems.csv"))))


def count(rs, comp_prefix, families=None):
    rs = [r for r in rs if r["component"].lower().startswith(comp_prefix.lower())]
    if families:
        rs = [r for r in rs if r["family"] in families]
    return len({(r["vendor"], r["repo"]) for r in rs}), len(rs)


def main():
    rs = rows()
    def line(comp, prefix, note, families=None):
        devs, rows_ = count(rs, prefix, families)
        return (f"| {comp} | {devs} | {rows_} | {note} |")

    table = [
        "| component | dumps with it | files | what the archive shows |",
        "| --- | --- | --- | --- |",
        line("Hans freezer (OplusHansManager)", "Hans freezer /",
             "`system_server` carrier `oplus-services.jar`, plus a `hans` binary in `system_ext/bin`", {"coloros"}),
        line("OplusProxyWakeLock", "Hans freezer /",
             "same carrier: `oplus-services.jar`", {"coloros"}),
        line("Athena process cleaner", "Athena",
             "`system_ext/app/Athena/Athena.apk`", {"coloros"}),
        line("GuardElf", "GuardElf",
             "**not shipped under that name** — no `guardelf*` file in any crawled ColorOS dump; the thermal side is `system_ext/bin/thermald`", {"coloros"}),
        line("Thermal daemon (vendor)", "Thermal daemon",
             "`system_ext/bin/thermald` on ColorOS", {"coloros"}),
        line("Qsguard", "Qsguard", "`system_ext/bin/qsguard` on ColorOS", {"coloros"}),
        line("Battery (per-app background)", "Battery (per-app",
             "`system_ext/app/Battery/Battery.apk`", {"coloros"}),
        line("PowerKeeper", "PowerKeeper",
             "`system_ext/app/PowerKeeper` or `system/app/PowerKeeper`", {"hyperos", "joyui"}),
        line("Greeze / Millet freezer", "Greeze",
             "`system_server` inside `system_ext/framework/miui-services.jar`", {"hyperos", "joyui"}),
        line("MIUI Security Center", "Security Center",
             "`MIUI{Security}Center*.apk` + `MIUISecurityAdd`", {"hyperos", "joyui"}),
        line("FreecessController", "FreecessController",
             "`system_server` inside `system/system/framework/services.jar`", {"oneui"}),
        line("Device Care (lool)", "Device Care",
             "`SmartManager_v6_DeviceSecurity.apk` where the dump ships it; some One UI dumps carry only the DeviceSecurity module", {"oneui"}),
        line("Device Health Manager (sdhms)", "Device Health Manager",
             "`SamsungDeviceHealthManagerService.apk` + `com.sec.android.sdhmssdk.framework-v1.jar`", {"oneui"}),
        line("PowerGenie", "PowerGenie",
             "**absent**: 0 of 26 Huawei/Honor dumps contain a `PowerGenie` folder — Honor ships `HnSystemManager` + `HnIAware`, Huawei `HwSystemManager` + `HwIAware`", {"emui", "magicos"}),
        line("iAware", "iAware",
             "`HwIAware.apk` on Huawei, `HnIAware.apk` on Honor", {"emui", "magicos"}),
        line("Phone Manager", "Phone Manager",
             "`HwSystemManager.apk` (+ its plugins) on Huawei, `HnSystemManager.apk` on Honor", {"emui", "magicos"}),
        line("ABE power manager", "ABE",
             "**absent as a folder**: 0 of 23 vivo/iQOO Android 13+ dumps have one; the dumps ship `IManager`, `IqooSecure`, `IqooPowerSaving`, `PowerEffectManager`, `SuperPowerSave`, `CleanSpeed`", {"funtouch"}),
        line("Phone Master", "Phone Master",
             "`PhoneMaster*.apk` on Tecno/Infinix/itel", {"hios"}),
        line("Mobile Manager / PowerMaster", "Mobile Manager",
             "`*MobileManager*.apk` on ASUS", {"zenui"}),
        line("Meizu security / power", "Security / power",
             "`MzSecurity.apk` + `PowerSaveModeHome`", {"flyme"}),
        line("AOSP freezer", "AOSP freezer",
             "`CachedAppOptimizer`, App Standby and Doze inside `framework/services.jar`", None),
    ]
    text = "\n".join(table)

    path = os.path.join(ROOT, "README.md")
    body = open(path).read()
    marker = "## Re-running"
    section = f"""## The components named in the brief, and what the archive actually has

{text}

The two absences are worth stating plainly, because both are named in most
write-ups: **PowerGenie** is not shipped as its own package in any Huawei or
Honor dump here (searched 26 dumps by folder name, 0 hits), and **ABE** is not
shipped as its own package in any vivo/iQOO Android 13+ dump (23 dumps, 0 hits).
Their behaviour is in the dumps under other names — `HnIAware`/`HwIAware` plus
the respective SystemManager, and vivo's `IManager`/`PowerEffectManager` —
so do not go looking for a `com.huawei.powergenie` directory that isn't there.
`GuardElf` likewise has no file of that name in the ColorOS dumps: the thermal
side shows up as `system_ext/bin/thermald` (plus `qsguard` on OnePlus/OPPO
builds) and the freeze side as `hans`.

"""
    if marker in body and "## The components named in the brief" not in body:
        body = body.replace(marker, section + marker)
        open(path, "w").write(body)
        print("README.md: component section added")
    else:
        print("README.md: component section already present")


if __name__ == "__main__":
    main()
