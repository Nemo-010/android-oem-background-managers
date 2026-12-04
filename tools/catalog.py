"""What to look for, per OEM family.

Each entry names the component, the package it usually lives behind, and a
regex matched against file/directory names inside the partitions where vendor
code sits. Generic entries are checked on every device, so vendor extras that
this table never heard of still get picked up.
"""

# family id -> [ (component, package, regex) ]
FAMILY = {
    "coloros": [
        ("Hans freezer / process-freeze manager (OplusHansManager, system_server)",
         "system_server", r"^oplus-services\.jar$"),
        ("Oplus framework add-ons", "", r"^oplus-framework\.jar$"),
        ("Oplus proxy wakelock force-release", "system_server", r"^oplus-services\.jar$"),
        ("Athena process cleaner", "com.oplus.athena", r"athena"),
        ("Battery (per-app background settings)", "com.oplus.battery",
         r"^battery$|oplus.*battery"),
        ("GuardElf thermal / power policy", "", r"guardelf"),
        ("Thermal daemon shipped by the vendor", "", r"^thermald$"),
        ("Qsguard (Oplus power/charge guard)", "", r"^qsguard$"),
        ("Power logging helper", "", r"^powerlog_manager\.sh$"),
        ("Oplus power / background guards", "com.oplus.*", r"oplus.*(power|guard|freez|clean)"),
    ],
    "hyperos": [
        ("Greeze / Millet freezer (GreezeManagerService, system_server)",
         "system_server", r"^miui-services\.jar$"),
        ("MIUI framework add-ons", "", r"^miui-framework\.jar$"),
        ("PowerKeeper (background restrictions)", "com.miui.powerkeeper", r"powerkeeper"),
        ("Security Center (autostart, battery saver)", "com.miui.securitycenter",
         r"securitycenter|miui.*security|security.*miui"),
        ("MIUI power / freeze helpers", "", r"miui.*(power|freez|clean)|(power|freez).*miui"),
    ],
    "oneui": [
        ("FreecessController (freezer, system_server)", "system_server", r"^services\.jar$"),
        ("Device Care / sleeping apps", "com.samsung.android.lool", r"lool|smartmanager|devicecare"),
        ("Device Health Manager (sdhms)", "com.samsung.android.sdhms", r"sdhms|devicehealth"),
        ("Samsung power / battery management", "", r"(samsung|sec).*(power|battery)|power(saving)?wizard|sbrowser.*power"),
    ],
    "magicos": [
        ("iAware resource scheduler (hwPfwService)", "system_server", r"^services\.jar$|iaware|hwpfw"),
        ("PowerGenie", "com.hihonor.powergenie", r"powergenie"),
        ("System manager (app launch control)", "com.hihonor.systemmanager",
         r"^(hn|hw)?(system|phone)manager$"),
        ("Honor power management", "", r"(honor|hn).*(power|battery|freez|guard)"),
    ],
    "emui": [
        ("iAware resource scheduler (hwPfwService)", "system_server", r"^services\.jar$|iaware|hwpfw"),
        ("PowerGenie", "com.huawei.powergenie", r"powergenie"),
        ("Phone Manager / app launch control", "com.huawei.systemmanager",
         r"^(hw)?(system|phone)manager$"),
        ("Huawei power management", "", r"(huawei|hw)(power|battery|freez|guard|iaware)"),
    ],
    "funtouch": [
        ("ABE power manager", "com.vivo.abe", r"\babe\b|vivo.*abe|powerabe"),
        ("i Manager (background / autostart)", "com.iqoo.secure",
         r"^imanager$|iqoo.*secure|pmsecure"),
        ("Permission manager (background start)", "com.vivo.permissionmanager",
         r"permissionmanager|permission.*manager"),
        ("vivo power manager / power insight", "",
         r"^(powereffectmanager|powerinsightengine|powerkeeper|vivo.*power)$"),
        ("Super power save", "", r"^superpowersave$"),
        ("vivo cleaner / background guard", "", r"^(cleanspeed|vivo.*clean|clean.*vivo)$"),
    ],
    "hios": [
        ("Phone Master (cleaner, freezer)", "com.transsion.phonemaster", r"phonemaster"),
        ("Transsion power management", "", r"transsion.*(power|clean|freez)|phonemaster"),
    ],
    "zenui": [
        ("Mobile Manager / PowerMaster (auto-start)", "com.asus.mobilemanager",
         r"mobilemanager|powermaster"),
        ("ASUS power management", "", r"asus.*(power|battery|mobile)|power.*asus"),
    ],
    "flyme": [
        ("Security / power management", "com.meizu.safe", r"meizu.*safe|^safe$|security"),
        ("Flyme power management", "", r"meizu.*(power|safe|battery)|flyme.*(safe|power)"),
    ],
    "myux": [
        ("Motorola background / power management", "", r"moto.*(power|battery|background|care)|devicecare"),
    ],
    "zui": [
        ("ZUI power management", "", r"(lenovo|zui).*(power|battery|clean|security)"),
    ],
    "myos": [
        ("nubia / RedMagic power management", "", r"(nubia|redmagic|zte).*(power|battery|clean|freez)"),
    ],
    "tclui": [
        ("TCL power management", "", r"tcl.*(power|battery|clean)"),
    ],
    "zte": [
        ("ZTE power management", "", r"(zte|nubia).*(power|battery|clean|freez)"),
    ],
    "hmdnokia": [
        ("HMD / Nokia power management", "", r"(hmd|nokia).*(power|battery|clean)"),
    ],
    "lgux": [
        ("LG power / battery saver", "", r"lg.*(power|battery|savemode)|savemode"),
    ],
    "nothing": [
        ("Nothing OS background management", "", r"nothing.*(power|battery|game|optimi)"),
    ],
    "joyui": [
        ("JOYUI services (Xiaomi-derived freezer)", "system_server", r"^miui-services\.jar$|^services\.jar$"),
        ("PowerKeeper", "com.miui.powerkeeper", r"powerkeeper"),
        ("Security Center", "com.miui.securitycenter", r"securitycenter"),
    ],
    "fairphone": [
        ("Fairphone power / battery management", "", r"fairphone.*(power|battery)|power.*fairphone"),
    ],
}

GENERIC = [
    ("AOSP freezer carrier (CachedAppOptimizer / App Standby / Doze)", "system_server",
     r"^services\.jar$"),
    ("AOSP framework carrier", "system_server", r"^framework\.jar$"),
    ("Freezer / background-freeze component", "", r"freez|greeze"),
    ("PowerKeeper", "com.miui.powerkeeper", r"powerkeeper"),
    ("PowerGenie", "com.*power.*", r"powergenie"),
    ("Phone Master", "com.transsion.phonemaster", r"phonemaster"),
    ("Athena process cleaner", "com.oplus.athena", r"athena"),
    ("Hans freezer", "OplusHansManager", r"hans"),
    ("GuardElf thermal / power policy", "", r"guardelf"),
    ("iAware scheduler", "", r"iaware"),
    ("Device Health Manager (sdhms)", "com.samsung.android.sdhms", r"sdhms"),
    ("Device Care", "com.samsung.android.lool", r"lool|devicecare"),
    ("Mobile Manager / PowerMaster", "com.asus.mobilemanager", r"mobilemanager|powermaster"),
    ("Battery / power-saver app", "",
     r"^power(saver|keeper|master)$|powersavemode|batterysaver"),
    ("Process cleaner / memory manager", "", r"cleanmaster|processclean|memoryclean|phonemaster"),
]

# Folder names probed only where a listing was cut short, so a component whose
# name sorts past the host's ~24 KB response limit is still found.
EXTRA = {
    "oneui": [("Device Care / sleeping apps", "com.samsung.android.lool", "SmartManager_v8"),
              ("Device Care / sleeping apps", "com.samsung.android.lool", "SmartManager_v7"),
              ("Device Care / sleeping apps", "com.samsung.android.lool", "SmartManager_v6"),
              ("Device Health Manager (sdhms)", "com.samsung.android.sdhms", "Sdhms"),
              ("Samsung power management", "", "SCPM")],
    "coloros": [("Athena process cleaner", "com.oplus.athena", "OplusAthena"),
                ("Battery (per-app background settings)", "com.oplus.battery", "OplusBattery"),
                ("Hans freezer / Oplus power guard", "", "OplusGuardElf"),
                ("Oplus power / background guards", "", "OplusPowerKeeper"),
                ("Oplus power / background guards", "", "OplusBatterySaver"),
                ("Oplus power / background guards", "", "OplusSafeCenter")],
    "hyperos": [("PowerKeeper (background restrictions)", "com.miui.powerkeeper", "PowerKeeper"),
                ("Security Center (autostart, battery saver)", "com.miui.securitycenter",
                 "MiuiSecurityCenter"),
                ("MIUI power / freeze helpers", "", "PowerSaveMode"),
                ("MIUI power / freeze helpers", "", "MiuiPowerKeeper")],
    "emui": [("PowerGenie", "com.huawei.powergenie", "PowerGenie"),
             ("Phone Manager / app launch control", "com.huawei.systemmanager", "SystemManager"),
             ("Phone Manager / app launch control", "com.huawei.systemmanager", "HwSystemManager"),
             ("iAware resource scheduler", "", "HwPowerGenie")],
    "magicos": [("PowerGenie", "com.hihonor.powergenie", "PowerGenie"),
                ("System manager (app launch control)", "com.hihonor.systemmanager", "SystemManager"),
                ("System manager (app launch control)", "com.hihonor.systemmanager", "HnSystemManager"),
                ("iAware resource scheduler", "", "HwPowerGenie")],
    "funtouch": [("ABE power manager", "com.vivo.abe", "Abe"),
                 ("i Manager (background / autostart)", "com.iqoo.secure", "Imanager"),
                 ("Permission manager (background start)", "com.vivo.permissionmanager",
                  "PermissionManager"),
                 ("vivo power / freeze management", "", "VivoPowerManager")],
    "hios": [("Phone Master (cleaner, freezer)", "com.transsion.phonemaster", "PhoneMaster"),
             ("Transsion power management", "", "TranssionPhoneMaster"),
             ("Transsion power management", "", "PhoneMaster")],
    "zenui": [("Mobile Manager / PowerMaster (auto-start)", "com.asus.mobilemanager",
               "MobileManager"),
              ("Mobile Manager / PowerMaster (auto-start)", "com.asus.mobilemanager",
               "AsusMobileManager"),
              ("ASUS power management", "", "PowerMaster")],
    "flyme": [("Security / power management", "com.meizu.safe", "Safe"),
              ("Security / power management", "com.meizu.safe", "MeizuSafe"),
              ("Flyme power management", "", "SecurityCenter")],
    "myux": [("Motorola background / power management", "", "MotoPower"),
             ("Motorola background / power management", "", "MotoCare"),
             ("Motorola background / power management", "", "DeviceCare")],
    "zui": [("ZUI power management", "", "ZuiPower"),
            ("ZUI power management", "", "LenovoPower")],
    "myos": [("nubia / RedMagic power management", "", "NubiaPower"),
             ("nubia / RedMagic power management", "", "RedMagicPower"),
             ("nubia / RedMagic power management", "", "ZtePower")],
    "zte": [("ZTE power management", "", "ZtePower"), ("ZTE power management", "", "NubiaPower")],
    "hmdnokia": [("HMD / Nokia power management", "", "HmdPower"),
                 ("HMD / Nokia power management", "", "NokiaPower")],
    "lgux": [("LG power / battery saver", "", "LGPower"), ("LG power / battery saver", "", "LGSaveMode")],
    "nothing": [("Nothing OS background management", "", "NothingPower"),
                ("Nothing OS background management", "", "NothingBattery")],
    "tclui": [("TCL power management", "", "TclPower")],
    "joyui": [("PowerKeeper", "com.miui.powerkeeper", "PowerKeeper"),
              ("Security Center", "com.miui.securitycenter", "MiuiSecurityCenter")],
    "fairphone": [("Fairphone power / battery management", "", "FairphonePower")],
}
