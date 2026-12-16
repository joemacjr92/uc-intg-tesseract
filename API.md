# Tesseract VP network API

Every Tesseract VP answers on its own address, port 8090: `http://<cube>:8090/`. The control page, the phone app and the on-screen display all use this API, so anything they do, you can do too. There's no login; keep it on your home network.

- Requests are plain HTTP. `GET` reads; `POST` changes something, with a form body (`key=value&key=value`) or query (`?key=value`).
- Answers are JSON unless noted.
- A Cube handles one request at a time. Poll at most a few times a second; for changes, use [events](#events-and-webhooks).

## Quick start

```bash
curl http://192.168.0.13:8090/api/info                        # what's playing and what goes out
curl http://192.168.0.13:8090/api/events                      # the state now, and recent changes
curl -X POST -d target_nits=120 http://192.168.0.13:8090/api/params     # change a setting
curl -X POST -d "http://192.168.0.20:8123/api/webhook/tesseract" http://192.168.0.13:8090/api/webhooks
```

## Events and webhooks

Tesseract VP watches these and reports each change:

| type | values |
|---|---|
| `source` | the app in front, by package (`org.xbmc.kodi`, `com.netflix.ninja`, `com.disney.disneyplus`...), or `hdmi` for the HDMI input |
| `playing` | `yes` / `no`: video on the screen |
| `hdr` | `HDR10`, `HLG`, `DV`, `SDR`, or `none` when nothing plays |
| `output` | the HDMI output mode and format, e.g. `2160p24hz 444,12bit` |
| `aspect` | the picture's shape once it has held 2 s, e.g. `2.39`, `1.85`, `1.78` (while playing) |
| `dtm` | `on` / `off`: tone mapping is working on HDR frames |
| `res`, `fps`, `allm` | the source's resolution (`2160p`...), frame rate (`23.976`), and `yes` / `no` for the HDMI source asking for low latency |
| `paused` | `yes` / `no`: a picture is up but no new frame has come for a second |
| `watching` | `yes` while a film plays; `no` once it stops or stays paused longer than the pause time (30 s; `POST /api/rules?pause=N`). This is "a film starts" / "a film stops" for lights. |

**Polling:** `GET /api/events?since=N` gives the state now and every change after event `N` (the last 64 are kept). Start with `since=0`, then pass the `last` you got:

```json
{"last":12,"state":{"source":"org.xbmc.kodi","playing":"yes","hdr":"HDR10","output":"2160p24hz 444,12bit","aspect":"2.39","dtm":"on"},
 "events":[{"id":12,"time":1795492000,"cube":"Living room Cube","type":"aspect","value":"2.39","was":"1.78","state":{...}}]}
```

**Webhooks:** each change is POSTed as one event (the object inside `events` above) to every URL you set. Only plain `http://` is supported. Use an IP address rather than a name, and the URL must answer within 1.5 s.

- `GET /api/webhooks`: `{"urls":[...]}`
- `POST /api/webhooks`: the body is the whole list, one URL per line. It replaces the old list; an empty body clears it.
- `POST /api/webhooks?test=1`: sends a test event (`"type":"test"`) to each URL.

### Home Assistant

1. In an automation, add a **Webhook** trigger and give it an ID, for example `tesseract`. Allow it from the local network, and allow POST.
2. Point the Cube at it: `curl -X POST -d "http://<home-assistant-ip>:8123/api/webhook/tesseract" http://<cube>:8090/api/webhooks`
3. Use the event in the automation. For example, lower the masking for scope films and dim the lights while a film plays:

```yaml
triggers:
  - trigger: webhook
    webhook_id: tesseract
    allowed_methods: [POST]
    local_only: true
actions:
  - choose:
      - conditions: "{{ trigger.json.type == 'aspect' and trigger.json.value | float > 2.2 }}"
        sequence:
          - action: cover.close_cover
            target: { entity_id: cover.screen_masking }
      - conditions: "{{ trigger.json.type == 'playing' }}"
        sequence:
          - action: light.turn_on
            target: { entity_id: light.cinema }
            data: { brightness_pct: "{{ 5 if trigger.json.value == 'yes' else 60 }}" }
```

`trigger.json.state` always holds all six values, so one automation can look at them together, for example HDR films only: `trigger.json.state.hdr == 'HDR10'`.

## Reading

| request | answer |
|---|---|
| `GET /api/info` | The source (size, frame rate, codec, HDR format, mastering display, MaxCLL/MaxFALL, colour), the HDMI output (mode, format, signal, colour, gamut) and, with the HDMI input on, `hdmi` (its signal) |
| `GET /api/status` | Tone mapping: `dtm.active`, peaks (null while idle), scene cuts, `aspect`, `bar_v`/`bar_h` (bar sizes), `peak` (`nits` the output is tone mapped to, and `key`, the setting that holds it: `target_nits_hdr` while HDR10 goes out, else `target_nits`), `params` (every setting), `limits` and `defaults` (each setting's range and default; `?lite=1` leaves them out), the histogram and curve. `?tv=1` marks the on-screen display as showing |
| `GET /api/hdmi` | The HDMI input: on, decoding, size, rate, colour, bits, HDR, ALLM, timing (`genlock` and `lock`), lip sync, `hdcp_stuck` and `hdcp_fixed` (HDCP recoveries tried and worked; test: create `/data/adb/cubevp/hdcp_stuck_test` to force the stuck state, delete it to end) |
| `GET /api/picture` | Clipping, crush and levels of the output picture |
| `GET /api/scopes` | CIE 1931 xy and Cb/Cr histograms of the output |
| `GET /api/wavehist?mode=rgb\|max\|luma` | Waveform counts per column (add `&color=1` for colour) |
| `GET /api/thumb` | A small thumbnail of the output (sRGB) |
| `GET /api/frame` | The latest captured output frame (PPM, 960x540 at most) |
| `GET /api/edid` | The EDID builder: mode, whether it's applied, the receiver's EDID |
| `GET /api/presets` | Saved presets: `{"presets":[{"name","params":{...}}]}`, each with every setting it holds |
| `GET /api/dtm-presets` | The three DTM preset slots (tone mapping only): `{"slots":[{"slot":1,"name":"..."}]}` |
| `GET /api/profiles` | Which preset each kind of source loads: `{"kind":"film","map":{"game","hdmi","film","video","sdr"}}` (`kind` is what is playing now) |
| `GET /api/pjlink` | The projector over PJLink: `host`, `ready` (a connection is open and waiting), `last` (command, reply, ms), `error`, and `black` (full black: `state` 0 off, 1 waiting, 2 picture off now; `mutes`, `skipped`) |
| `GET /api/name` | This Cube's name: `{"name":"..."}` |
| `GET /api/health` | Real problems, for the phone app's alerts: `{"problems":[{"kind","id","t","text"}]}` (`t`: when, unix seconds). `kind` is `update` (the last install failed), `hdcp` (the HDMI input's HDCP is stuck and only a Cube restart fixes it), `rollback` (the previous brain was put back), `crash` (the brain stopped and was started again) or `panic` (the Cube restarted after a system crash); only the latest of each, and `id` changes with each new one |
| `GET /api/cubes` | The Tesseract VPs on this network, this one first: `{"scanning":false,"cubes":[{"ip","name"}]}`. A scan takes about a second; ask again while `scanning` is true |
| `GET /api/cube` | This Cube's own Fire OS settings: `{"sleep","hdr","adb","restart","bootanim","bootsound","boothave"}` (`bootanim` 1: our start-up animation; `bootsound` 1: its sound plays; `boothave` 1: the animation is on this Cube). `POST /api/cube?set=<sleep\|hdr\|adb\|bootanim\|bootsound>&val=<0\|1>` changes one and answers the same |
| `GET /api/backup` | Every setting file as one JSON download |

## Changing

| request | does |
|---|---|
| `POST /api/params` | Settings, as `key=value&...` (names and ranges in `/api/status` `params` and `limits`); saved at once. Examples: `target_nits` (the display's SDR peak), `target_nits_hdr` (its peak in its HDR mode, for HDR out HDR10), `out_rate` (0 app default, 1 match the film), `aspect_mode`, `out_gamut`, `low_latency` |
| `POST /api/defaults` | Every setting back to its default; the display peak is kept unless `keep_peak=0` |
| `POST /api/presets` | `action=save\|load\|delete&name=...` |
| `GET` or `POST /api/preset?load=<name or number>` | Load a saved preset by name (spaces as `%20`) or by its place in `/api/presets`, one request for a remote's button; `?dtm=1\|2\|3` loads a DTM preset slot |
| `POST /api/profiles` | `kind=game\|hdmi\|film\|video\|sdr&preset=<name>` (an empty preset clears it) |
| `POST /api/dtm-presets` | `action=save\|load\|delete&slot=1\|2\|3` (`&name=...` with save): the tone-mapping settings only |
| `POST /api/pjlink` | `host=<ip>&pass=<password>` sets the projector (empty host: none); `do=on\|off\|blank\|unblank\|mute\|unmute\|status\|mutestate` sends one PJLink command (`blank` is picture off, `mute` picture and sound) |
| `POST /api/osd?show=1\|0` | Show or hide the on-screen display |
| `GET or POST /api/aspect?ratio=2.39\|auto&mode=off\|fill\|top\|bottom\|anamorphic\|scope\|custom` | One call to set Aspect from a remote or Home Assistant; either part may be left out. Reply `{"ok","aspect_mode","aspect_force"}`. Example: `curl "http://192.168.0.13:8090/api/aspect?mode=scope&ratio=2.39"` |
| `POST /api/power?do=sleep` | Puts the Cube to sleep, as Sleep on the TV's Settings does |
| `POST /api/hdmi?on=1\|0` | Run the HDMI input on the video layer, or stop it |
| `POST /api/cec?...` | HDMI-CEC: see [HDMI-CEC devices](#hdmi-cec-devices) |
| `POST /api/amazon?open=home\|settings\|0` | Amazon's home screen or its Settings, or back to ours |
| `POST /api/key?code=<keycode>` | Send an Android key code to the app in front |
| `POST /api/restore` | The JSON from `/api/backup`: every file written back, settings reloaded |
| `POST /api/rollback` | The previous Tesseract VP version back in place, restarted |
| `POST /api/webhooks` | See [events](#events-and-webhooks) |


## Presets and profiles, worked through

A **preset** is a named copy of every setting. There is no call that edits one key inside a saved preset: change the live settings, then save over it under the same name.

```
curl -X POST -d "action=load&name=Cinema" http://192.168.0.13:8090/api/presets        # make it the live settings
curl -X POST -d "target_nits=120&hl_adj=1" http://192.168.0.13:8090/api/params       # change what you want
curl -X POST -d "action=save&name=Cinema" http://192.168.0.13:8090/api/presets        # save over it (same name replaces it)
curl -X POST -d "action=delete&name=Old" http://192.168.0.13:8090/api/presets
```

`GET /api/presets` returns each preset with all its settings, so a tool can show or compare them. A **DTM preset** (`/api/dtm-presets`, slots 1 to 3) holds only the tone-mapping settings, so loading one leaves the output, aspect and calibration alone.

A **profile** links a kind of source to a preset, and that preset loads by itself when such a source starts:

```
curl -X POST -d "kind=sdr&preset=Daylight" http://192.168.0.13:8090/api/profiles     # SDR sources load Daylight
curl -X POST -d "kind=sdr&preset=" http://192.168.0.13:8090/api/profiles             # and back to none
```

Kinds: `game` (ALLM or a game console), `hdmi` (the HDMI input), `film` (HDR films), `video` (other video), `sdr` (SDR video). A preset loaded this way changes the settings mid-film, so keep profile presets to what that source needs.

**Integration validation status:** The request shapes above are documented by the API reference, but they are not all confirmed against the physical processor. Earlier testing of `POST /api/presets` using query parameters returned HTTP 200 with an application-level error (`{"ok":false,"error":"give the preset a name"}`). A demo handler using form fields was not authoritative proof of live firmware behavior. The newer direct-load routes (`/api/preset?load=...` and `?dtm=1|2|3`), DTM slot operations, and profile writes still require live success-response and state-convergence validation before being exposed as Remote controls. Keep full presets, DTM presets, and profile mappings distinct. See [live API discovery](docs/API_DISCOVERY.md#8-presets-and-profiles) and the [development handoff](docs/DEVELOPMENT_HANDOFF.md).

## Pages

`GET /` is the control page, and `GET /tv` the on-screen display's page.


## Automations

Rules that act on what plays: when all of a rule's conditions have held for 2 s, its actions run once, and again only after the conditions stop holding and start again. The control page edits them under Profiles > Automations.

| Method | Path | What |
|---|---|---|
| GET | `/api/rules` | `{"rules":[{"on","name","when","then","active"}],"state":{...}}`: every rule, whether it matches now, and the state they are matched against |
| POST | `/api/rules` | the body replaces every rule: one a line, `on\|name\|conditions\|actions` |
| POST | `/api/rules?test=N` | runs rule N's actions now |
| POST | `/api/rules?pause=N` | how long a pause still counts as watching, in seconds (default 30; `GET` shows it as `"pause"`) |

Conditions (`;` between, all must hold): `source=hdmi,netflix` (the app in front, by a part of its name, or `hdmi`), `playing=yes|no`, `hdr=SDR,HDR10,HDR10+,DV,HLG`, `res=2160p,1080p,720p,SD`, `fps>23`, `fps<31`, `fps=23.976`, `aspect>2.0`, `aspect<1.85`, `allm=yes|no`, `dtm=on|off`, `watching=yes|no`, `paused=yes|no`. And `for>N`: the conditions must hold N seconds before the actions run (default 2), so a trailer playing in an app's menu doesn't turn the lights off.

Actions (`;` between, in order): `profile=<name>`, `webhook=<http://...>` (POSTs `{"rule","cube","state"}`), `cec=on|off|tv_on|tv_off|amp_on|amp_off|standby_all` or one device (`cec=on:5`, `cec=off:0`, `cec=input:4`, `cec=route:1.2.0.0`), `ir=<code name>` (a code from IR devices below; `ir=Fan down*3` presses it three times), `lens=<memory>` (one of the projector's lens memories, see Lens memory below), `scene=<name>` (runs a one-tap scene, see Scenes below).

A rule that already matches when the brain starts or the rules are saved runs then without its `ir=` codes, so a light with one on/off button isn't flipped by a restart; they are sent from the next time its conditions start to hold. `?test=N` sends them anyway.

Lights off as a film starts, on again when it stops or stays paused:

```
1|Lights off|watching=yes;for>5|ir=Lights off
1|Lights on|watching=no|ir=Lights on
```

Example: `1|Scope film|hdr=HDR10,DV;fps>23;fps<31;aspect>2.0|profile=Cinema;webhook=http://192.168.0.5:8123/api/webhook/lights_off`

Each run is also an event (`"type":"rule"`), so Home Assistant sees it. The event state now carries `res`, `fps` and `allm` as well.

## Scenes

One-tap scenes: a name and steps run in order, from the phone app's buttons, its home-screen widget and quick-settings tiles, or an automation (`scene=Movie night`). Kept in `/data/adb/cubevp/scenes.conf` (in the backup), so every phone shares them. Before anything is saved the two starting scenes are listed (`"saved":false`): `Movie night|cube=wake;cec=on;open=home` and `Off|cec=off`.

| Method | Path | What |
|---|---|---|
| GET | `/api/scenes` | `{"saved","scenes":[{"name","steps"}],"running","last":{"name","ok","msg","ago"}}`; `running` is the scene going now (or null), `last` how the last run went (`msg` is `done` or what went wrong), `ago` seconds since |
| GET | `/api/scenes?apps=1` | `{"apps":["org.xbmc.kodi",...]}`: the apps a scene can open |
| POST | `/api/scenes?run=NAME` | runs it in the background (any case); 404 if there's no such scene. A newer run stops what is left of an older one |
| POST | `/api/scenes` | the body, one scene a line (`name\|step;step;...`), replaces them all; steps that don't check out are dropped. 8 scenes, 12 steps each |

Steps: `cube=wake|sleep` (the Cube itself), `cec=on|off|tv_on|tv_off|amp_on|amp_off|standby_all` or one device (`on:5`, `off:0`, `input:4`, `route:1.2.0.0`, as `/api/cec`), `ir=<code name>` (`*N` for N presses), `wait=N` (1 to 30 s), `open=home|hdmi|<package>` (our home screen, the HDMI input, or an app). Names: printable, without `| ; " \ & =`, 40 bytes at most.

```
Movie night|cube=wake;cec=on;wait=3;ir=Light;open=home
Off|cec=off;wait=2;ir=Light
```

Each run is also an event (`"type":"scene"`). Cost: nothing while idle; a run is a few ms of CPU, plus a short Java start (about 0.3 s of one core) for each `cube=` or `open=` step.

## HDMI-CEC devices

The display, the amp and sources on HDMI-CEC: the control page's Input & Output > Devices, the overlay's Devices menu and the phone app's device strip all use this. The brain hears the bus through the CEC driver's own frame log (the kernel log), so `GET` reads its copy and puts nothing on the bus; a scan runs at start and on request, and a device that appears later is asked by itself. The rules are kept in `/data/adb/cubevp/cec.conf`.

| Method | Path | What |
|---|---|---|
| GET | `/api/cec` | `{"gen","own":{"la","pa"},"scanning","age_s","devices":[...],"audio":{"volume","mute","db","to"},"active","routes":{...},"fireos":[...],"undo","log":[{"ago","s"}]}`. `gen` changes whenever anything does |
| POST | `/api/cec?do=scan` | asks every logical address again (about 2 s of bus time) |
| POST | `/api/cec?do=on\|off\|input\|ask&to=LA` | one device: wake (`<Image View On>` for the display, its Power On key otherwise), standby, show it (the display and amp to it; behind the Cube, its HDMI input opens), ask its details again |
| POST | `/api/cec?do=key&to=LA&key=K` | a remote key: `up down left right ok back menu setup input info power power_on power_off vol_up vol_down mute play stop pause`. Volume keys answer with the new level |
| POST | `/api/cec?do=sam_on\|sam_off&to=5` | the amp's System Audio Mode (on keeps the input showing) |
| POST | `/api/cec?do=route&key=PA` | the input path, e.g. `1.2.0.0` (`<Set Stream Path>`; the Cube's own address or `cube`: `<Active Source>`) |
| POST | `/api/cec?do=on\|off\|tv_on\|tv_off\|amp_on\|amp_off\|vol_up\|vol_down\|mute\|active\|standby_all` | the older names: the display and amp together; volume goes to its owner |
| POST | `/api/cec?set=RULE&val=V` | one rule, saved |
| POST | `/api/cec?fire=KEY&val=ours\|fire\|0\|1` | one of Fire OS's own behaviours; `fire=all&val=ours` all of them; `fire=undo` puts back what Fire OS had before the first change |

A device: `{"la","name","type","maker","vendor","pa","pa_known","power","ver","sam","seen_s","behind","can":{...}}`. `power` 0 on, 1 standby, 2 turning on, 3 turning off, -1 not known. `behind` is a source on the Cube's own HDMI input. `can` is what it answers to, each 1 yes, 0 no (it refused with `<Feature Abort>`, or didn't do it), -1 not tried yet: `status name address vendor version wake standby keys volume audio_mode routing`.

Rules (`routes`): `power_on`, `power_off` (logical addresses, e.g. `0,5`: wake and sleep with the Cube), `standby` (`list` those, `all` the whole bus, `none`), `display_off` (`cube`, the default, as Fire OS did; `amp`, `both`, `none`: what follows the display going to standby with its own remote), `play` (`none`, `cube` or a path: as a film starts), `play_wake` (0 or 1: wake the `power_on` devices first), `vol` (`auto`, `amp`, `display`), `src.<pa>` (`none`, `back` to the Cube while a film plays, `show` it: a source that asks for the screen). Until `power_on`/`power_off` are set, the older `power_all` setting decides; setting them keeps `power_all` in step. The amp's input changes on waking only with the `cec_switch` setting.

Fire OS's own (`fireos`, each `{"k","name","what","now","fire","ours"}`): `cec` (Fire OS's CEC service, keep on), `sleep_in` (Fire OS sleeps the Cube on any `<Standby>`: Settings secure `block_cec_standby`), `sleep_out` (Fire OS turns the display off with the Cube: global `hdmi_control_auto_device_off_enabled`), `otp` ("Wake the display and amp only on a remote press", a Devices setting: Fire OS's One Touch Play on Home: Amazon's DCS sends it on every Home, real or sent by software, and only the master `hdmi_control_enabled` stops it; ours drops Fire OS's `<Image View On>`, `<Text View On>` and `<Active Source>` on the wire (the module's kprobe on `hdmitx_cec_write`, parameter `cec_guard`) unless a key was pressed on a remote in the 30 s before, or a scene, automation, IR code or Devices action of ours ran (the brain writes `cec_allow`); with a module without the probe, a wake nobody asked for is put straight back to standby. Kept in the flag file `cec_otp_guard`).

Cost: one thread asleep in `read()` on the kernel log, one worker that wakes once a second for a few string compares (the film-start rule); a scan is about 2 s of bus time.

## IR devices

The Cube's own IR blaster sends codes to anything with an infrared remote (fans, lights, an amp); its IR receiver learns them from that remote. Codes are kept in `/data/adb/cubevp/ir_codes.conf` (in the backup) and sent by name, from the control page (Input & Output > IR devices), an automation (`ir=`) or this API.

| Method | Path | What |
|---|---|---|
| GET | `/api/ir` | `{"blaster","receiver","learning":{"state","left","name","msg"},"last","codes":[{"name","what","carrier","edges","frames"}]}`. `learning.state` is `none`, `waiting`, `done`, `timeout` or `failed`; `last` is the last send's result |
| GET | `/api/ir?code=NAME` | one code in full: on/off times in µs, carrier, repeats, and as Pronto hex |
| POST | `/api/ir?do=send&code=NAME[&times=N]` | sends it (N presses, 0.25 s apart) |
| POST | `/api/ir?do=learn&name=NAME` | the receiver listens for 10 s: press the button on the other remote, pointed at the Cube. Poll `GET /api/ir` for the result. `do=learn_stop` stops it |
| POST | `/api/ir?do=add&name=NAME&proto=P&addr=A&cmd=C[&sub=S]` | a code by protocol: `NEC`, `NECext`, `Samsung32`, `RC5`, `RC6`, `SIRC`, `SIRC15`, `SIRC20` (also IRDB's `NEC1`, `NECx1`, `Sony12`...). Numbers in decimal or `0x` hex |
| POST | `/api/ir?do=add&name=NAME&proto=pronto` | the body is a Pronto hex code (`0000 006D ...`) |
| POST | `/api/ir?do=add&name=NAME&proto=raw[&carrier=38000]` | the body is on/off times in µs, starting with on |
| POST | `/api/ir?do=import[&prefix=Fan]` | the body is a Flipper Zero `.ir` file (Flipper-IRDB) or IRDB csv rows (`functionname,protocol,device,subdevice,function`); every button is added, named with the prefix in front |
| POST | `/api/ir?do=delete&code=NAME`, `do=rename&code=NAME&to=NEW` | |
| POST | `/api/ir?do=copy_from&cube=IP` | copies every code from another Tesseract VP (same remotes in another room); codes with the same name are replaced |

Learned codes that are NEC, Samsung, Sony, RC5 or RC6 are recognised and stored clean (with their own carrier); anything else is kept as captured, its repeats averaged. The blaster sends at most 256 on/off times a press, which fits every common remote but not some air-conditioner codes.

## Lens memory

The projector's own lens memories (zoom, shift and focus, saved in its menu), recalled when the picture's shape changes. The XGIMI TITAN has no IR receiver, so the Cube reaches it over its network ADB (port 5555), which its user allows once on the projector's screen ("Always allow from this computer"). The Cube has its own ADB key (`/data/adb/cubevp/adbkey`, made on first use, not in the backup). The projector's address is kept with its MAC in `projector`, so a new DHCP address is found again; its memories are read into `lens_memories`.

| Method | Path | What |
|---|---|---|
| GET | `/api/lens` | `{"state","ip","model","msg","memories":[{"id","name"}],"candidates":[ip...]}`. `state` is `none` (not set up), `looking`, `off` (not answering), `asking` (the Allow question is on the projector's screen), `refused` or `ok`. `candidates` are the other devices with ADB open, from the last look |
| POST | `/api/lens?do=find` | finds the allowed projector (where it was, by its MAC, then the network) and reads its lens memories |
| POST | `/api/lens?do=pair&ip=IP` | offers this Cube's key to that device: answer its question on the projector within 60 s |
| POST | `/api/lens?do=recall&name=NAME` | recalls that lens memory; done once the projector reports it is at the position (up to 20 s) |
| POST | `/api/lens?do=forget` | forgets the projector and its memories |

Automations: `1|Lens: scope films|playing=yes;aspect>2.0;for>5|lens=Scope` and `1|Lens: 16:9|playing=yes;aspect<1.9;for>5|lens=Flat`. Recalls are at least 10 s apart (the last one wins), so a film that changes shape often doesn't keep the motors running.

## Calibration software and LUTs

Each calibration set (`sdr`, and `hdr` for HDR being tone mapped) can carry a greyscale table (1D, per channel) and a 3D LUT, applied after the Calibration settings on the signal going to the display. Each table is made for one signal: the 2.2 output, or PQ when HDR10 out is on. It is used only while its set goes out in that signal. Tables are kept in `/data/adb/cubevp/cal/` (not in the backup, which holds `calib.conf` only).

| Method | Path | What |
|---|---|---|
| GET | `/api/calib` | `{"sets":{"sdr":{"grey","grey_points","lut"},"hdr":{...}},"patches":{"set","raw","levels"},"resolve":{"pc","state"},"pgen":{"on","state"}}`. A table is `{"size","signal":"gamma"\|"pq","on","name"}` or null |
| POST | `/api/lut?set=hdr\|sdr[&domain=pq\|gamma][&name=..]` | The body is a Resolve `.cube`: `LUT_1D_SIZE` (the greyscale), `LUT_3D_SIZE` (2 to 65 points, interpolated tetrahedrally), or both (the 1D one in front). Without `domain`, the set's signal now. Up to 16 MB |
| POST | `/api/calib` | Form fields: `set=hdr\|sdr` (the patches' set), `raw=1` (patches skip the calibration, for measuring a new LUT), `levels=video\|full` (what the software calls black and white: 16-235 or 0-255 at 8 bits), `resolve=<PC address>\|off`, `pgen=0\|1`, `<set>_grey_on=0\|1`, `<set>_lut_on=0\|1`, `clear=<set>_grey\|<set>_lut` |
| POST | `/api/calib` | `patch=r,g,b[&max=1023][&bg=r,g,b][&window=x,y,w,h]` shows one patch (codes at `max`, window as shares of the screen); `stop=1` ends it |

Patches are values of the output signal itself: with HDR10 out they are PQ, sent as HDR10 with your peak as mastering peak and MaxCLL (the output passes HDR through while they show); otherwise they are the 2.2 signal. Calibration software drives them in three ways:

- **Calman, DisplayCAL, ColourSpace**: pick "DaVinci Resolve" (Calman), Resolve (DisplayCAL) or the network server (ColourSpace) as the pattern source, then set `resolve=` to that PC's address. The Cube connects to it on TCP 20002 (`address:port` for another port). Both message forms are read: Calman/DisplayCAL's (`color`, `background`, `geometry`) and ColourSpace's (`shapes`, `rectangle`, `colex`).
- **HCFR**: pick "Raspberry Pi" (PGenerator) as the generator; HCFR finds the Cube by itself (UDP 1977, TCP 85). Both HCFR modes work: plain rectangles and its "Display triplets" template.
- **Calman's PGenerator source** (UPGCI, TCP 2100).

When the software disconnects, the video comes back.
