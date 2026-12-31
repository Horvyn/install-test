"""drive_reel.py: plays Claude's part in /horvyn:reel, on a brand-new computer, to prove a customer's
reel works from start to finish without anybody touching a laptop.

It runs every reel program exactly the way the reel skill tells Claude to: always through the
skill's own starter (reel.sh on a Mac, reel.ps1 on Windows), with only plain words on the command
line, and free text written into small JSON files first. Step numbers below follow the skill.

    python drive_reel.py <programs folder of the installed plugin>

It stops at the first step that fails and says which one. Exit code 0 = a reel was delivered.
"""
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

CLIENT = 'test-bakery'          # a made-up client: lowercase letters and dashes, as the skill asks
SHORT = 'first-reel'            # the reel's short name


def fail(step, why):
    """Stop the whole run with one plain sentence naming the step that broke."""
    print(f'\nFAILED at {step}: {why}')
    sys.exit(1)


def kit_folder():
    """Where the install puts the reel tools for this person (same rule as the starters)."""
    if os.name == 'nt':
        return Path(os.environ['LOCALAPPDATA']) / 'Social by Horvyn' / 'reels'
    return Path.home() / 'Library' / 'Application Support' / 'Social by Horvyn' / 'reels'


def reel(programs, step, program, *words, expect_ok=True):
    """Run one reel program through the skill's starter, print what it says, return its output."""
    if os.name == 'nt':
        line = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                str(programs / 'reel.ps1'), program, *words]
    else:
        line = ['/bin/sh', str(programs / 'reel.sh'), program, *words]
    print(f'\n=== {step}: {program} {" ".join(words)}')
    done = subprocess.run(line, capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = (done.stdout or '') + (done.stderr or '')
    print(out.rstrip())
    if expect_ok and done.returncode != 0:
        fail(step, f'{program} ended with code {done.returncode}')
    return out


def write(path, data):
    """Write one small JSON file, the way Claude does with its file tools."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


def make_videos(kit, inbox, speech_file):
    """Two phone-shaped test videos with the kit's own ffmpeg: one person 'talking' (the computer's
    own voice, real words), one silent moving shot."""
    settings = json.loads((kit / 'kit.json').read_text(encoding='utf-8'))
    ffmpeg = settings['ffmpeg']
    inbox.mkdir(parents=True, exist_ok=True)
    talk = [ffmpeg, '-hide_banner', '-loglevel', 'error', '-y',
            '-f', 'lavfi', '-i', 'testsrc2=size=1080x1920:rate=30',
            '-i', str(speech_file), '-shortest',
            '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(inbox / 'talk.mp4')]
    broll = [ffmpeg, '-hide_banner', '-loglevel', 'error', '-y',
             '-f', 'lavfi', '-i', 'testsrc2=size=1080x1920:rate=30', '-t', '6',
             '-vf', 'hue=h=90', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-an', str(inbox / 'shop.mp4')]
    for line in (talk, broll):
        done = subprocess.run(line, capture_output=True, text=True)
        if done.returncode != 0:
            fail('making the test videos', done.stderr.strip())


def build_edl(rushes):
    """The cut plan Claude would write (step 7): the talking line first, then a silent shot, a title."""
    talk = next((r for r in rushes['rushes'] if r['kind'] == 'talking'), None)
    if talk is None:
        fail('step 6', 'the speech tool heard no words in the talking video: ' + json.dumps(
            [{k: r.get(k) for k in ('file', 'kind', 'speech')} for r in rushes['rushes']]))
    words = talk['words']
    # As the skill asks: no dead air between pieces. Split the talking line wherever the speaker
    # pauses (a gap of more than 0.35 s between two words), one piece per stretch of speech.
    groups = [[words[0]]]
    for word in words[1:]:
        if word['start'] - groups[-1][-1]['end'] > 0.35:
            groups.append([])
        groups[-1].append(word)
    pieces, length = [], 0.0
    for group in groups:
        start = max(0.0, group[0]['start'] - 0.05)
        end = min(talk['duration'], group[-1]['end'] + 0.1)
        pieces.append({'rush': talk['file'], 'in': round(start, 2), 'out': round(end, 2), 'sound': True})
        length += end - start
    shop = next(r for r in rushes['rushes'] if r['file'] == 'shop.mp4')
    pieces.append({'rush': shop['file'], 'in': 1.0, 'out': 4.0, 'sound': False})
    length += 3.0
    return {'version': 1, 'client': CLIENT, 'target_s': round(length), 'speed': 1.0,
            'pieces': pieces,
            'texts': [{'text': 'Fresh bread every morning', 'start': 0.0, 'end': 2.0, 'style': 'title'}]}


def main():
    programs = Path(sys.argv[1]).resolve()
    speech_file = Path(sys.argv[2]).resolve()
    kit = kit_folder()
    clients = kit.parent / 'clients'
    print(f'Computer: {platform.system()} {platform.machine()} {platform.mac_ver()[0] or platform.version()}')
    print(f'Programs (from the installed plugin): {programs}')

    # Step 1: the tool check after the install must say READY.
    out = reel(programs, 'step 1', 'doctor')
    if 'NOT READY' in out or 'READY' not in out:
        fail('step 1', 'the tool check did not say READY')

    # Step 4 (part): the client's look, written by Claude, then its font fetched.
    folder = clients / CLIENT
    write(folder / 'brand.json', {
        'name': 'Test Bakery', 'language': 'en',
        'colors': {'primary': '#002A54', 'secondary': '#FFDA2B', 'background': '#FFFEF8', 'text': '#212529'},
        'fonts': {'heading': 'Montserrat', 'body': 'Montserrat'},
        'keywords': ['Test Bakery'],
        'captions': {
            'title': {'font': 'Montserrat', 'weight': 700, 'size': 96, 'color': '#FFFFFF',
                      'outline_color': '#000000', 'outline': 4, 'shadow': 0, 'position': 'top', 'animation': 'type'},
            'body': {'font': 'Montserrat', 'weight': 700, 'size': 64, 'color': '#FFFFFF',
                     'outline_color': '#000000', 'outline': 3, 'shadow': 1, 'position': 'bottom',
                     'animation': 'pop', 'words': 6}}})
    # A free font must never be called "not free". GitHub's shared test machines can hit Google
    # Fonts' hourly limit: the program then says "could not reach" and, like Claude, we try again.
    for attempt in range(4):
        out = reel(programs, 'step 4 font', 'get_font', CLIENT, 'Montserrat', '700', expect_ok=False)
        if 'free collection' in out:
            fail('step 4 font', 'a free font (Montserrat) was reported as not free')
        if 'could not reach Google Fonts' not in out or attempt == 3:
            break
        print('Google Fonts refused for now: waiting 2 minutes, then trying again (as Claude would).')
        time.sleep(120)
    if 'Family name for the look: Montserrat' not in out:
        fail('step 4 font', 'the font tool did not give back the family name Montserrat')

    # Step 3: the inbox, then the videos dropped in it.
    out = reel(programs, 'step 3', 'park_rushes', CLIENT)
    settings = json.loads((kit / 'kit.json').read_text(encoding='utf-8'))
    inbox = Path(settings['reels']) / CLIENT / 'inbox'
    make_videos(kit, inbox, speech_file)
    print(f'Videos in the inbox: {sorted(p.name for p in inbox.iterdir())}')

    # Step 4 (part): the sample picture on the customer's own video, then the approved rules.
    work = kit / 'work' / CLIENT
    write(work / 'sample.json', {'video': 'talk.mp4', 'title': 'Fresh bread every morning',
                                 'subtitle': 'We bake everything here before seven'})
    out = reel(programs, 'step 4 sample', 'sample_frame', CLIENT)
    if 'Sample:' not in out:
        fail('step 4 sample', 'no sample picture was named')
    write(folder / 'rules.json', {'reel': {'approved': '2026-12-31', 'source': 'brand only',
                                           'punctuation': 'remove', 'speed': 1.0, 'length_s': 12,
                                           'rules': ['Short and warm']}})

    # Step 6: analyse the videos (no past reel: an empty pace list).
    write(work / 'pace.json', [])
    out = reel(programs, 'step 6', 'analyze_rushes', CLIENT, SHORT, '--pace')
    line = next((l for l in out.splitlines() if l.startswith('Reel folder:')), None)
    if not line:
        fail('step 6', 'no reel folder was named')
    reel_folder = Path(line.split(':', 1)[1].strip())
    reel_name = reel_folder.name
    rushes = json.loads((kit / 'work' / CLIENT / reel_name / 'rushes.json').read_text(encoding='utf-8'))

    # Step 7: the plan (Claude's part), written to edl.json.
    edl = build_edl(rushes)
    write(reel_folder / 'edl.json', edl)
    print('\nPlan written:', json.dumps(edl))

    # Step 8: render, then the 10 checks.
    reel(programs, 'step 8 render', 'render_roughcut', CLIENT, reel_name)
    out = reel(programs, 'step 8 checks', 'qa_check', CLIENT, reel_name, expect_ok=False)
    delivery = reel_folder / 'delivery'
    found = sorted(p.name for p in delivery.iterdir()) if delivery.is_dir() else []
    print(f'\nDelivered files: {found}')
    proof = Path(os.environ.get('PROOF_DIR', 'proof'))
    proof.mkdir(parents=True, exist_ok=True)
    for p in list(delivery.glob('*')) + list((kit / 'work' / CLIENT).rglob('*.jpg')):
        shutil.copy2(p, proof / p.name)
    for wanted in ('rough-cut.mp4', 'rough-cut-clean.mp4', 'captions.srt'):
        if wanted not in found:
            fail('step 8 checks', f'{wanted} was not delivered (the 10 checks did not all pass)')
    print('\nPASSED: a reel was made from start to finish on this computer.')


if __name__ == '__main__':
    main()
