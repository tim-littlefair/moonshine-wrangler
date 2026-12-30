import os
import re
import subprocess
import zipfile


_log_level_prefix = ""

def set_indent_level(level):
    global _log_level_prefix
    _log_level_prefix=_LOG_PER_LEVEL_INDENT*level

# extract_streams_and_paths accepts a parameter which can be a simple string
# for archives directly in the filesystem, or tuple of order 3 for 
# nested archives (which may be nested to any depth).
# The nested archive tuple consists of:
# + the name of the item to be extracted relative to the innermost archive
# + the extracted byte stream for the item
# + a list of paths to nesting archives, beginning with filesystem path to 
#   the outermost archive, ending with the innermost archive (outermost
#   and innermost may be the same item)

def _fn(archive_path):
    if isinstance(archive_path,str):
        return archive_path
    else:
        _check_archive_tuple(archive_path)
        return archive_path[0]

def _check_archive_tuple(archive_path):
    assert isinstance(archive_path, tuple)
    assert len(archive_path)==3

def _stream(archive_path):
    _check_archive_tuple(archive_path)
    return archive_path[1]

def _nesting_archives(archive_path):
    _check_archive_tuple(archive_path)
    return ":".join(archive_path[2])


def extract_streams_and_paths(archive_path, extension_list = [ ".xapk", ".apk", ".zip"]):
    global _log_level, _log_level_prefix

    print(f"{_log_level_prefix}Processing streams extracted from {_fn(archive_path)}")
    archive_zf = None
    if isinstance(archive_path,str):
        archive_zf = zipfile.ZipFile(archive_path)
    else: 
        archive_zf = zipfile.ZipFile(_stream(archive_path))
    retval = []
    for zi in archive_zf.filelist:
        #print(zi.filename)
        for ext in extension_list:
            if zi.filename.endswith(ext):
                #print(zi.filename+ " is an archive with extension " + ext)
                next_level_archive_path = (zi.filename, archive_zf.open(zi.filename), None)
                retval += extract_streams_and_paths(next_level_archive_path,extension_list)
                continue
        # If none of the archive extensions matched, process as a simple stream
        #print(zi.filename+ " is not an archive")
        stream = archive_zf.open(zi.filename)
        retval += [ (stream, zi.filename, None), ]
    return retval

def save_file(stream_from_apk, apk_path, tone_mobile_dir):
    global _log_level, _log_level_prefix
    os.makedirs(tone_mobile_dir, exist_ok=True)
    _, extension = os.path.splitext(apk_path)
    if extension in ( ".xml", ".package", ".plugin",".dex"):
        basename = os.path.basename(apk_path)
        save_path = os.path.join(tone_mobile_dir,basename)
        while os.path.exists(save_path):
            save_path += "-"
        print(f"{_log_level_prefix}Saving file {apk_path} to {save_path}")
        open(save_path,"wb").write(stream_from_apk.read())

def find_strings(stream_from_apk, apk_path, tone_mobile_dir):
    os.makedirs(tone_mobile_dir, exist_ok=True)
    #print(f"{_log_level_prefix}Processing {apk_path}")
    string_item_separator="\n!\n"
    strings_result = subprocess.run(
        f'''/bin/sh -c "/usr/bin/strings -n 7 -w -s'{string_item_separator}' " ''',
        capture_output=True, text=False, shell=True,
        input=stream_from_apk.read(),
    )
    # Examining the 'strings' output from various files in the Tone LT and Tone 
    # Mobile installers has shown that thhere are two types interesting strings 
    # which we might find.  One type consists of exactly one JSON object, starting and 
    # ending with lines containing the single characters '{' and '}'.
    # The other type (only found for one string extracted from Tone Mobile files)
    # consists of a JSON object as described above
    # followed immediately by a JSON array starting and ending with lines
    # containing the single characters '[' and ']'
    _JSON_OBJECT_PREFIX = re.compile(re.compile(r'^\{\n\s+"([^"]+)":\s*"([^"]+)"'))
    other_strings = None # []
    for s in strings_result.stdout.split(b'\n!\n'):
        candidate_string = str(s,"utf-8")
        match1 = _JSON_OBJECT_PREFIX.match(candidate_string)
        if match1 is not None:
            # This string definitely contains an object (which might or might not be
            # followed by an array)
            # Either way, the output file for the object is named based on the 
            # object's first name/value pair.
            object_fname = f"{tone_mobile_dir}/{match1.group(1)}-{match1.group(2)}.json"
            start_of_array_offset= candidate_string.find("\n}\n[\n")
            if start_of_array_offset == -1:
                # The candidate string only contains an object.
                open(object_fname,"wt").write(candidate_string)
                print(f"{_log_level_prefix}Saved JSON snippet {object_fname}")
            else:
                # The candidate string contains an object followed by an array
                open(object_fname,"wt").write(candidate_string[0:start_of_array_offset+3])
                print(f"{_log_level_prefix}Saved JSON snippet {object_fname}")
                # The array contains mappings from FenderId/to the UI presentation 
                # name for each DSP unit module (grouped by amplifier family)
                object_fname = f"{tone_mobile_dir}/FenderIdNameMapping.json"
                open(object_fname,"wt").write(candidate_string[start_of_array_offset+3:])
                print(f"{_log_level_prefix}Saved JSON snippet {object_fname}")
        elif "\n" not in candidate_string and "[" not in candidate_string:
            continue
        elif other_strings is not None:
            other_strings += [ candidate_string.strip() ]
        else:
            pass
    if other_strings is not None and len(other_strings)>0:
        other_strings_fname = f"{tone_mobile_dir}/other_strings-{os.path.basename(apk_path)}.txt"
        other_strings_stream = open(other_strings_fname,"wt")
        other_strings_stream.write("\n^^^^^^^^^^^\n".join(other_strings))
        print(f"{_log_level_prefix}Wrote {len(other_strings)} other strings to {other_strings_fname}")


