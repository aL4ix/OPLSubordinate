import subprocess
import re
import os
import glob
import shutil
import py7zr
from dataclasses import dataclass


@dataclass
class Result:
    src: str
    dest: str


def extract_id_from_iso(iso_path):
    result = subprocess.run(
        ['7z', 'l', iso_path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    if result.returncode != 0:
        print(f'Error listing files: {result.stderr}')
        return

    for line in result.stdout.splitlines():
        line = line.strip()

        match = re.search(r'(SLUS|SCUS)_\d{3,}\.\d{2}', line)

        if match:
            matched = match.group(0)
            return matched
    return ''


def rename(iso_path):
    game_id = extract_id_from_iso(iso_path)
    if game_id:
        directory, original_filename = os.path.split(iso_path)

        new_file_path = os.path.join(
            directory, game_id + '.' + original_filename)

        if os.path.exists(new_file_path):
            print(f'Rename file? "{iso_path}" "{new_file_path}"')
            input()
            os.rename(iso_path, new_file_path)
    else:
        print("Could not find game_id")


def add_art_one(ps2opl_path, iso_path, archive):
    ps2opl_art_path = f'{ps2opl_path}ART'
    with py7zr.SevenZipFile(art_repo_7z_path, mode='r') as archive:
        files_to_extract = add_art_multiple(ps2opl_path, ps2opl_art_path, iso_path, archive)
        extract(files_to_extract, archive, ps2opl_art_path)


def extract(files_to_extract, archive, ps2opl_art_path):
    if files_to_extract:
        targets = [file.src for file in files_to_extract]
        print("Extracting all files...")
        archive.reset()
        archive.extract(path=ps2opl_art_path, targets=targets)

        for file in files_to_extract:
            src_file = file.src
            dest_file = file.dest
            _, ext = os.path.splitext(src_file)
            extracted_file_path = os.path.join(ps2opl_art_path, src_file)
            os.rename(extracted_file_path, dest_file)


def add_art_multiple(ps2opl_path, ps2opl_art_path, iso_path, archive):
    game_id = extract_id_from_iso(iso_path)
    art_repo_path = f'PS2/{game_id}'
    files = """BG
COV
COV2
ICO
LAB
LGO
SCR
SCR2"""

    files_to_extract = []
    file_count = 1

    for file in files.splitlines():
        game_id_with_file = f'{game_id}_{file}'
        src_file_pattern = f'{art_repo_path}/{game_id_with_file}'

        matching_files = [
            f for f in archive.getnames() if f.startswith(src_file_pattern)]

        if matching_files:
            for src_file in matching_files:
                _, ext = os.path.splitext(src_file)
                if file_count == 1:
                    file_num = ''
                else:
                    file_num = str(file_count)
                dest_file = f'{ps2opl_art_path}/{game_id_with_file}{file_num}{ext}'

                if not os.path.exists(dest_file):
                    print(f"Queued for extraction: {src_file} to {dest_file}")
                    files_to_extract.append(Result(src_file, dest_file))
                    if file == 'SCR' and file_count < 2:
                        file_count += 1
                    else:
                        break
    return files_to_extract


def scan_ps2opl_folder(ps2opl_path, art_repo_7z_path):
    dvd_path = f'{ps2opl_path}/DVD/*.iso'
    ps2opl_art_path = f'{ps2opl_path}ART'
    matching_files = glob.glob(dvd_path)
    for file in matching_files:
        rename(file)
    matching_files = glob.glob(dvd_path)
    files_to_extract = []
    with py7zr.SevenZipFile(art_repo_7z_path, mode='r') as archive:
        for file in matching_files:
            files_to_extract.extend(add_art_multiple(
                ps2opl_path, ps2opl_art_path, file, archive))
        extract(files_to_extract, archive, ps2opl_art_path)


if __name__ == '__main__':
    ps2opl_path = '/path/to/ps2opl/'
    art_repo_7z_path = '/path/to/ps2opl/ARTs.7z'
    scan_ps2opl_folder(ps2opl_path, art_repo_7z_path)
