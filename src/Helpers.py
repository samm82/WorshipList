## @file   Helpers.py
#  @brief  Contains helper functions for the modules.
#  @author Samuel Crawford
#  @date   6/4/2026

import json
import tkthread

from os import _exit
# Use of os._exit inspired by https://stackoverflow.com/a/1489838/10002168
# "Safer" methods aren't necessary since there are only two threads (GUI and
#    processing) and only text files are being accessed.
from pathlib import Path
from pathvalidate import is_valid_filename, sanitize_filename

from GUI_Helpers import popupError

sharpNotes = ['F','F#','G','G#','A','A#','B','C','C#','D','D#','E'] * 2  # noqa: E231
flatNotes = ['F','Gb','G','Ab','A','Bb','B','C','Db','D','Eb','E'] * 2  # noqa: E231
validKeys = set(sharpNotes + flatNotes)

numList = ["i", "ii", "iii", "iv", "v", "vi", "vii"]


## @brief  Gets the current values of the settings.
#  @return The current settings as a dictionary.
def getSettings():
    with Path("Settings.json").open() as settings_json:
        settings = json.load(settings_json)
    return settings


## @brief          Gets the value of a setting from its key.
#  @param[in] key  The setting's key.
#  @return         The setting's value.
#  @throw          KeyError if the key isn't valid.
def getSetting(key: str):
    return getSettings()[key]


## @brief           Checks a file name to ensure it is valid.
#  @param[in] name  The file name.
#  @return          True if the name is valid, otherwise False.
def checkFileName(name):
    reserved = {'CON', 'PRN', 'AUX', 'NUL', 'COM1', 'COM2', 'COM3', 'COM4',
                'COM5', 'COM6', 'COM7', 'COM8', 'COM9', 'LPT1', 'LPT2',
                'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'}
    return is_valid_filename(name) and name.upper() not in reserved


## @brief  Derives a Windows filename stem without changing the displayed title.
def songFileStem(title: str) -> str:
    # Leave space for the four-character ".txt" extension.
    return sanitize_filename(title, platform="Windows", max_len=251)


## @brief  Maps selectable song titles to the files they actually came from.
def getValidSongs() -> dict[str, Path]:
    filesByTitle = {}
    for path in sorted(Path(getSetting("SONG_PATH")).glob("*.txt")):
        if not path.is_file():
            continue
        try:
            with path.open() as fp:
                title = fp.readline().strip()
        except (OSError, UnicodeError):
            continue
        if title:
            filesByTitle.setdefault(title, []).append(path)

    # Reserve actual titles before disambiguating any imported duplicates.
    songs = {title: paths[0] for title, paths in filesByTitle.items()}
    for title, paths in filesByTitle.items():
        for path in paths[1:]:
            base = label = f"{title} [{path.name}]"
            n = 2
            while label in songs:
                label = f"{base} ({n})"
                n += 1
            songs[label] = path
    return dict(sorted(songs.items()))


## @brief         Gets a list of notes in the given key.
#  @details       Exits if it encounters an error.
#  @param[in] key The key of the song.
#  @return        A list of notes in the given key.
def getNotes(key):
    # Checks if key is valid

    if key not in validKeys:
        tkthread.call(
            popupError, "The key \"" + key + "\" isn't recognized.")
        _exit(-1)

    if len(key) > 1:
        if key[1] == "#":
            notes = sharpNotes
        elif key[1] == "b":
            notes = flatNotes
    elif key in ["C", "F"]:
        notes = flatNotes
    else:
        notes = sharpNotes

    # Gets notes of the major scale started at the given key

    noteList = []
    note = notes.index(key)
    for i in list(range(7)):
        noteList.append(notes[note])
        if i == 2:
            note += 1
        else:
            note += 2

    return noteList


## @brief       Checks if a "chord" is valid.
#  @param[in] c The "chord" to be checked.
#  @return      True if the "chord" is valid and False otherwise.
def checkValidChord(c: str):
    if c in {"|", "new", "same"}:
        return True
    elif c[0] == "x":
        return len(c) > 1 and c[1:].isdecimal()
    elif c[0] == "(":
        return checkValidChord(c[1:])
    elif c[-1] == ")":
        return checkValidChord(c[:-1])
    elif c.count("/") == 1:
        c, bass = c.split("/")
        return checkValidChord(c) and checkValidChord(bass)
    elif c.endswith("sus"):
        # Suspended chords aren't minor
        return checkValidChord(c[:-3]) and c.isupper()
    elif c.startswith(("b", "#")):
        return checkValidChord(c[1:])
    else:
        return c.lower() in numList and (c.islower() or c.isupper())


## @brief              Gets chord from Roman numeral based on list of notes.
#  @details            Exits if it encounters an error.
#  @param[in] noteList A list of notes in the key of the song.
#  @param[in] chord    The chord from the song file (represented as a Roman numeral).
#  @param[in] fileName The name of file with student information.
#  @return             The chord converted from the Roman numeral.
def getChord(noteList, chord: str, fileName):
    if chord.count("/") == 1:
        chord, bass = chord.split("/")
        chord = f"{getChord(noteList, chord, fileName)}/" + \
                f"{getChord(noteList, bass.upper(), fileName)}"

    elif chord.endswith("sus"):
        # Checks if suspended chord is minor, and retrieves it from list if it is NOT
        if not chord[:-3].isupper():
            tkthread.call(
                popupError,
                f"Suspended chords aren't minor (see {fileName}).")
            _exit(-1)
        chord = f"{getChord(noteList, chord[:-3], fileName)}sus"

    else:
        acc = 0
        if chord.startswith("b"):
            acc = -1
            chord = chord[1:]
        elif chord.startswith("#"):
            acc = 1
            chord = chord[1:]
        minor: bool = chord.islower()

        # Checks if chord is valid, and retrieves it from list if it is
        if chord.lower() not in numList:
            tkthread.call(
                popupError, f"The chord \"{chord}\" in {fileName} isn't recognized.")
            _exit(-1)
        chord = noteList[numList.index(chord.lower())]

        # Find "out of key" chord when applicable
        if acc:
            accList = flatNotes if acc == -1 else sharpNotes
            # TODO: will this always work?
            try:
                chord = accList[flatNotes.index(chord) + acc]
            except ValueError:
                chord = accList[sharpNotes.index(chord) + acc]

        # Handle if chord is minor
        if minor:
            chord += "m"

    return chord


## @brief       Removes extraneous spaces from a string
#  @param[in] s The string to be processed
#  @return      The input string with only one space between each "word"
def reduceWhitespace(s):
    return " ".join([x.strip() for x in s.strip().split() if x.strip()])
