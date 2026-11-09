#! /bin/sh

# Check that one of the correct Python virtual environments has been activated
which_python=$(which python)
if [ "$which_python" = "$(pwd)/_work/.pyvenv/bin/python" ]
then
    echo Python running from $(pwd)/_work: $which_python
elif [ echo "$which_python" | grep -q "ml-sdk" ]
then
    echo Python running from maneline SDK: $which_python
else
    echo Unexpected Python: $which_python
    echo Python virtual environment for sandbox not found in an expected position
    echo This script must be run from the root directory of the sandbox and
    echo must be running after activating a Python venv at ./_work/.pyvenv.
    # exit 91
fi

if [ "$1" = "--clean" ]
then
    cd _work
    rm -rf reference_files fuse_data tone_lt_data tone_mobile_data
    cd ..
fi

time python moonshinewrangler/_get_working_resources.py

if [ -d ./_work/fuse_data ]
then
    echo Using previously populated fuse_data
else
    time python moonshinewrangler/process_fuse_installer.py
fi

if [ -d ./_work/tone_lt_data ]
then
    echo Using previously populated tone_lt_data
else
    time python moonshinewrangler/process_tone_lt_installer.py
fi

if [ -d ./_work/tone_mobile_data ]
then
    echo Using previously populated tone_mobile_data
else
    time python moonshinewrangler/process_tone_mobile_xapk.py
fi

if [ "X" = "Y" ] && [ -d ./_work/fender_device_manager_data ]
then
    echo Using previously populated fender_device_manager_data
else
    time python moonshinewrangler/process_fender_device_manager_app.py
fi





