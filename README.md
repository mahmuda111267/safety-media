# Safety Media

Desktop tool to help people report photos/videos shared without consent (Facebook, Instagram, TikTok)
and find where a photo/video has been posted.

It cannot delete other people's posts (only platforms can). It prepares reports and opens the official pages.

## Run
- **Windows:** download `SafetyMedia-Windows.zip` from Releases and run `SafetyMedia-Windows.exe`
  (or install Python 3 and double-click `run_windows.bat`).
- **Mac:** `SafetyMedia-Mac.zip` from Releases (or `./run_linux_mac.sh`).
- **Linux:** `SafetyMedia-Linux.zip` from Releases (or `./run_linux_mac.sh`; needs `python3-tk`).

Evidence is stored in `~/.safety_media/evidence.json`. Tests: `pip install pytest pillow && pytest`.
