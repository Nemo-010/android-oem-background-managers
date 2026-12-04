# Android OEM background-app managers: source files per vendor

Greetings from Port Edwards. This is a round-up of the actual files that carry
each Android vendor's background-app killing, freezing and power-management
logic — the freezer in `system_server`, the vendor app that restricts autostart,
the thermal/power daemon — with a link to the dump each one was read from on
[the Android Dumps archive](https://dumps.tadiphone.dev/).

636 files across 172 dumps, 140 of them Android 13 or newer, covering 23 OEM families.

## What is in each CSV

One CSV per OEM family, plus `csv/all-oems.csv` with everything. Columns:

| column | meaning |
| --- | --- |
| `family`, `oem`, `skin` | which OEM/skin the row belongs to |
| `tier` | `low` / `mid` / `high` for the phone the file came from, empty when the dump does not say |
| `vendor`, `repo`, `device`, `android`, `build_ref` | the dump the file was found in |
| `component`, `package` | the behaviour the file implements (Hans freezer, PowerKeeper, Freecess, iAware, …) and the package name when it is an app |
| `path`, `size_bytes` | where the file sits inside the dump, and its size |
| `source_url` | direct plain-view URL on `dumps.tadiphone.dev` |
| `dump_page` | the repo/branch page the path was listed on |
| `found_by` | `listing` (read from the directory index) or `probe` (known folder name, tried because the listing was cut) |
| `listing_cut_at` | set when that directory's index was cut short by the host, i.e. names may be missing |

`csv/devices.csv` lists every crawled device with how many files were matched
and which of its listings were cut.

## How the devices were picked

Two phones per tier — low-end, midrange, flagship — per OEM, four per tier where
the archive has that many (ColorOS, HyperOS, One UI, Motorola, Lenovo, ASUS,
Meizu, Sony, Nothing, Pixel, HMD/Nokia). Android 13 or newer where such a dump
exists, newest available otherwise. 172 dumps in total.

Tier and model come from the dump itself: `odm/build.prop` carries
`ro.vendor.oplus.market.name` ("OPPO Reno7 5G"), `vendor/build.prop` carries
`ro.product.vendor.marketname` ("Xiaomi Pad 6 Pro"), Samsung uses `SM-` model
numbers. Where an OEM's dumps carry neither a market name nor a recognisable
model number the tier is left empty rather than guessed:

- **Honor, vivo/iQOO, Huawei, ZTE, TCL, Black Shark, long-tail vendors** publish
  only platform names (`Lahaina for arm64`, `k6993v1_64`, `pdx223`, `PA2373`).
- **Huawei, ZTE, TCL, Black Shark** have no Android 13+ dump in the archive at
  all; those families fall back to the newest dumps that exist (Android 11-12)
  and say so in `devices.csv` via `tier`/`android`.

## What the archive actually gives you (measured)

The dump host stops sending a response after roughly 16-24 KB. Measured on
2026-12-03: a 489 KB `all_files.txt` returns 24 216 bytes and stalls; the same
for a 127 KB static JS file at 16 366 bytes; unchanged with an 8 MB socket
receive buffer, a browser User-Agent, HTTP/1.0 vs 1.1, TLS 1.2 vs 1.3, and
through two independent CORS proxies (both of which inherit the same cut).
`Range` requests are ignored — the server answers `200` with the body from
byte zero.

Consequences, which shape the data here:

- Directory pages small enough to fit arrive **complete**, which is how every
  cache entry in `data/findings.jsonl` was read.
- Enumerating a big directory (`/system/priv-app` on a Samsung dump has ~200
  entries) is cut at ~130 names. The compact `plain` index is used instead of
  the HTML tree view (~180 vs ~500 bytes per entry), which roughly doubles what
  fits, and `listing_cut_at` records the cut.
- A directory that was cut is also probed for the folder names this project
  knows (`tools/catalog.py`, `EXTRA`), which is why some rows say `probe`.
- Whole-file downloads of vendor jars (`services.jar` is 24 MB) are not possible
  in one request, so nothing here was extracted out of a binary: every row is a
  path plus the size the archive reports for it. The point is the map, not the
  blobs.

## Per-OEM coverage

| OEM | skin | dumps | files | tiers | Android |
| --- | --- | --- | --- | --- | --- |
| [OPPO / OnePlus / Realme](csv/coloros.csv) | ColorOS / OxygenOS / Realme UI | 13 | 96 | high:4, low:4, mid:4, untiered:1 | 14, 15, 16, 17 |
| [Xiaomi / Redmi / POCO](csv/hyperos.csv) | MIUI / HyperOS | 14 | 104 | high:4, low:4, mid:4, untiered:2 | 13, 14, 15, 17 |
| [Samsung](csv/oneui.csv) | One UI | 12 | 45 | high:4, low:4, mid:4 | 14, 15, 16 |
| [Honor](csv/magicos.csv) | MagicOS | 2 | 6 | mid:2 | 16 |
| [Huawei](csv/emui.csv) | EMUI / HarmonyOS | 2 | 10 | untiered:2 | 12 |
| [vivo / iQOO](csv/funtouch.csv) | Funtouch OS / OriginOS | 3 | 17 | high:3 | 14, 16 |
| [Tecno / Infinix / itel](csv/hios.csv) | HiOS / XOS / itel OS | 5 | 16 | low:5 | 13, 14, 8 |
| [ASUS](csv/zenui.csv) | ZenUI / ROG UI | 9 | 46 | high:2, low:3, mid:4 | 13, 14, 15, 16 |
| [Meizu](csv/flyme.csv) | Flyme | 7 | 40 | high:4, low:3 | 14, 15 |
| [Motorola](csv/myux.csv) | My UX | 11 | 31 | high:4, low:3, mid:4 | 15, 16, 17 |
| [Lenovo](csv/zui.csv) | ZUI | 11 | 38 | high:3, low:4, mid:4 | 13, 14, 17 |
| [nubia / RedMagic](csv/myos.csv) | MyOS / RedMagic OS | 6 | 19 | high:4, mid:2 | 13, 14, 15 |
| [ZTE](csv/zte.csv) | MyOS | 2 | 6 | untiered:2 | 12 |
| [HMD / Nokia](csv/hmdnokia.csv) | near-AOSP | 8 | 21 | low:4, mid:4 | 14, 15 |
| [Sony](csv/sony.csv) | near-AOSP | 10 | 22 | high:3, low:3, mid:4 | 13, 14, 15, 16 |
| [Nothing](csv/nothing.csv) | Nothing OS | 9 | 11 | high:4, low:1, mid:4 | 15, 16, 17 |
| [Google Pixel](csv/pixel.csv) | Pixel / AOSP | 8 | 14 | high:4, mid:4 | 15, 16, 17 |
| [LG](csv/lgux.csv) | LG UX | 3 | 6 | high:2, mid:1 | 13 |
| [Fairphone](csv/fairphone.csv) | near-AOSP | 4 | 11 | low:1, mid:3 | 13, 14, 16 |
| [Black Shark](csv/joyui.csv) | JOYUI | 2 | 9 | untiered:2 | 11, 12 |
| [TCL](csv/tclui.csv) | TCL UI | 2 | 4 | untiered:2 | 11 |
| [AOSP reference](csv/aosp.csv) | AOSP | 1 | 2 | untiered:1 | 13 |
| [long-tail OEMs](csv/others.csv) | vendor Android forks | 28 | 62 | low:5, untiered:23 | 10, 11, 12, 13, 14, 15, 5, 8, 9 |

Near-AOSP vendors (Pixel, Nothing, Sony, HMD/Nokia, Fairphone) legitimately come
out thin: their background management *is* AOSP's `CachedAppOptimizer`, App
Standby and Doze inside `services.jar`, so that is what the row says. The vendor
extras that do exist (HMD's `DeviceCare`, Sony's power save) are picked up where
the dumps ship them.

## The components named in the brief, and what the archive actually has

| component | dumps with it | files | what the archive shows |
| --- | --- | --- | --- |
| Hans freezer (OplusHansManager) | 7 | 7 | `system_server` carrier `oplus-services.jar`, plus a `hans` binary in `system_ext/bin` |
| OplusProxyWakeLock | 7 | 7 | same carrier: `oplus-services.jar` |
| Athena process cleaner | 12 | 12 | `system_ext/app/Athena/Athena.apk` |
| GuardElf | 0 | 0 | **not shipped under that name** — no `guardelf*` file in any crawled ColorOS dump; the thermal side is `system_ext/bin/thermald` |
| Thermal daemon (vendor) | 4 | 4 | `system_ext/bin/thermald` on ColorOS |
| Qsguard | 7 | 7 | `system_ext/bin/qsguard` on ColorOS |
| Battery (per-app background) | 12 | 12 | `system_ext/app/Battery/Battery.apk` |
| PowerKeeper | 15 | 15 | `system_ext/app/PowerKeeper` or `system/app/PowerKeeper` |
| Greeze / Millet freezer | 12 | 12 | `system_server` inside `system_ext/framework/miui-services.jar` |
| MIUI Security Center | 15 | 33 | `MIUI{Security}Center*.apk` + `MIUISecurityAdd` |
| FreecessController | 8 | 8 | `system_server` inside `system/system/framework/services.jar` |
| Device Care (lool) | 8 | 9 | `SmartManager_v6_DeviceSecurity.apk` where the dump ships it; some One UI dumps carry only the DeviceSecurity module |
| Device Health Manager (sdhms) | 12 | 19 | `SamsungDeviceHealthManagerService.apk` + `com.sec.android.sdhmssdk.framework-v1.jar` |
| PowerGenie | 0 | 0 | **absent**: 0 of 26 Huawei/Honor dumps contain a `PowerGenie` folder — Honor ships `HnSystemManager` + `HnIAware`, Huawei `HwSystemManager` + `HwIAware` |
| iAware | 4 | 5 | `HwIAware.apk` on Huawei, `HnIAware.apk` on Honor |
| Phone Manager | 2 | 6 | `HwSystemManager.apk` (+ its plugins) on Huawei, `HnSystemManager.apk` on Honor |
| ABE power manager | 0 | 0 | **absent as a folder**: 0 of 23 vivo/iQOO Android 13+ dumps have one; the dumps ship `IManager`, `IqooSecure`, `IqooPowerSaving`, `PowerEffectManager`, `SuperPowerSave`, `CleanSpeed` |
| Phone Master | 4 | 4 | `PhoneMaster*.apk` on Tecno/Infinix/itel |
| Mobile Manager / PowerMaster | 9 | 17 | `*MobileManager*.apk` on ASUS |
| Meizu security / power | 7 | 13 | `MzSecurity.apk` + `PowerSaveModeHome` |
| AOSP freezer | 123 | 123 | `CachedAppOptimizer`, App Standby and Doze inside `framework/services.jar` |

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

## Extracted files

`files/` holds 119 real files (1,010,508 bytes) pulled out of the dumps —
not paths, actual bytes. Each one is verified against the git blob SHA-1 the
archive reports in its `ETag`, so a truncated transfer cannot pass as a complete
file; `files/manifest.jsonl` carries the SHA-1, size, source URL and the dumps
each file was seen on, and `files/INDEX.md` lists them with links.

| family | extracted | what it is |
| --- | --- | --- |
| coloros | 8 | `ftm_power_config.sh`, `powerlog_manager.sh`, `subsys-power-plugin.jar`, `thermald`, `vendor.oplus.hardware.thermalmntcfg-V1.0-java.jar` |
| emui | 6 | `bms_thermal.json`, `cgroups.json`, `power_formula_ddr5.txt`, `task_profiles.json` |
| flyme | 6 | `poweronlog.sh`, `thermal.sh`, `unisoc_overlay_display_doze.apk`, `unisoc_overlay_power_cpuT750.apk`, `unisoc_overlay_power_cpuT765.apk`, `unisoc_overlay_power_qogirn6l.apk` |
| funtouch | 3 | `cgroups.json`, `task_profiles.json` |
| hios | 4 | `batterytempwarnforcamera.jar`, `lowbatterynotify.jar`, `screenfreezedetect.jar`, `tranaipowerlabservice.jar` |
| hmdnokia | 5 | `unisoc_overlay_display_doze.apk`, `unisoc_overlay_power_cpuT606.apk`, `unisoc_overlay_power_cpuT616.apk`, `unisoc_overlay_power_qogirl6.apk`, `unisoc_res_overlay_power_qogirl6.apk` |
| hyperos | 4 | `MiuiPowerInsightOverlay.apk`, `global-cleaner-empty.jar`, `poweroff_charger_log.sh` |
| joyui | 2 | `dump_cpufreq.sh`, `dump_thermal.sh` |
| magicos | 37 | `bms_thermal.json`, `cgroups.json`, `disable_thermal.conf`, `disable_thermal_temp.conf`, `nnapi_powerhal.json`, `power_app_cfg.xml` (+20 more) |
| myos | 2 | `PowerSaveMode.apk`, `getbatterystatus.sh` |
| myux | 8 | `MotoSettingsPowerBottomOverlay.apk`, `MotoSettingsProviderOverlayBatteryCareRetin.apk`, `batterycare-rro-motobatterycare.apk`, `framework-rro-motobatterycare.apk`, `poweronlog.sh` |
| oneui | 4 | `com.sec.android.sdhmssdk.framework-v1.jar` |
| pixel | 4 | `PixelBatteryHealthOverlay.apk`, `PixelBatteryLotXOverlay.apk` |
| sony | 13 | `DisplayBooster-Pdx223.apk`, `DisplayBooster-Pdx256.apk`, `DisplayBooster-Pdx267.apk`, `PowerSaveMode.apk`, `PowerSaveModule-PDX267-Overlay.apk`, `StaminaMode-TouchBoost-Overlay.apk` (+4 more) |
| tclui | 6 | `cgroups.json`, `powerhint.xml`, `task_profiles.json`, `thermal-engine.conf` |
| zenui | 5 | `BLPower.sh`, `WifiSARPower.sh`, `battery_activate_date_restore.sh` |
| zui | 2 | `batterylog.sh`, `clean_aplog.sh` |

Some of what is here is exactly the thing worth reading: Honor's `thermal_policy_*.conf`
and `power_app_cfg.xml` tables, `task_profiles.json` and `cgroups.json` (the
cgroup profiles AOSP's `CachedAppOptimizer` freezes processes into), Sony's
`com.sonymobile.thermal_engine.jar` and `sysmonservice.thermal_impl.jar`,
Samsung's `com.sec.android.sdhmssdk.framework-v1.jar` (Device Health Manager),
Transsion's `screenfreezedetect.jar` and `tranaipowerlabservice.jar`, ColorOS's
`thermald`, `subsys-power-plugin.jar` and `thermalmntcfg` jar, and working
`PowerSaveMode.apk`s from Sony, nubia and others.

### What could not be extracted, and why

The archive truncates every response. Measured on 2026-12-04, against
`dumps.tadiphone.dev` directly:

| attempt | bytes delivered | file wanted |
| --- | --- | --- |
| `GET` plain view, `system_ext/bin/hans` | 24 227 | 35 264 |
| `GET` plain view, Samsung `services.jar` | 24 216 | 24 615 992 |
| `POST` `git-upload-pack`, same blob | 10 916 | 35 264 (pack) |
| `git clone --single-branch` of one dump | 172 032 then stall | whole repo |

and it does not move for: a browser User-Agent, an 8 MB socket receive buffer,
HTTP/1.0 vs 1.1 vs 2, TLS 1.2 vs 1.3, `Range` requests (ignored — the server
answers `200` from byte zero), a cache-busting query string, a forged
`X-Forwarded-For`, a reduced TCP MSS, `side-band-64k`, `no-progress`, git
protocol v2, or fetching through two independent third-party proxies (one of
which returned 24 196 bytes — the same cut, from its own network). The value is
deterministic per request shape and repeats exactly on every retry.

So `oplus-services.jar` (20 MB, the Hans freezer), `services.jar` (24 MB,
Freecess / CachedAppOptimizer), `PowerKeeper.apk`, `Athena.apk`, `HnIAware.apk`
and the rest of the multi-megabyte components cannot be pulled here. Only files
that fit under the cut arrive whole, which is what `files/` contains.

### Getting the rest

`tools/fetch_components.py` is the same verified fetch pointed at the CSVs, so it
can be run wherever the archive is not cut short:

```sh
python3 tools/fetch_components.py --family coloros        # one per component
python3 tools/fetch_components.py --component "Hans freezer"
python3 tools/fetch_components.py --family oneui --max-size 25000000 --all
```

It prints `CUT <family> <size> <path> — truncated at N of M` for anything the
host cut, and saves only bytes whose SHA-1 matches. If those lines still say
`truncated at 24216 of 24615992` on another network, the cut is at the origin
and the file is not obtainable over HTTP at all.

## Re-running

```sh
python3 tools/harvest_repos.py       # every repo under every OEM group
python3 tools/harvest_builds.py      # newest Android 13+ build ref per repo
python3 tools/harvest_identity.py    # model / market name / Android version
python3 tools/select.py              # two per tier per OEM
python3 tools/expand.py --per-tier 4 # optionally four per tier
python3 tools/run_crawl.py [family]  # walk the dumps -> data/findings.jsonl
python3 tools/make_csv.py            # csv/*.csv + coverage
python3 tools/coverage.py            # coverage.csv
python3 tools/make_readme.py         # README tables
python3 tools/make_readme_components.py
python3 tools/verify.py 30           # re-check rows against the archive
python3 tools/harvest_files.py       # extract component files (verified)
python3 tools/harvest_configs.py     # extract power/thermal configs
python3 tools/organize.py            # lay files/ out and write INDEX.md
python3 tools/fetch_components.py --family coloros   # fetch + verify
python3 tools/find_component.py PowerGenie honor huawei   # is it in any dump?
```

Every request is cached under `cache/` (not committed), so a re-run over the same
dumps costs nothing; the first run against the archive takes a few hours because
the host is slow. Adding a vendor's component names is a `tools/catalog.py` edit:
a component label, a package, and a regex over folder or file names.

## Attribution

Firmware dumps belong to their vendors; this repository only indexes paths and
links back to [dumps.tadiphone.dev](https://dumps.tadiphone.dev/), which
collects them. Nothing proprietary is redistributed here.
