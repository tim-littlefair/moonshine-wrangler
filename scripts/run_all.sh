#! /bin/sh

# Check that one of the correct Python virtual environments has been activated
which_python=$(which python)
preferred_python=$(pwd)/_work/.pyvenv/bin/python
if [ ! -d "$(dirname $preferred_python)" ]
then
    echo This script requires a dedicated Python virtual environment
    echo with the Python executable at $preferred_python.
    echo Run the following commands to create and activate the 
    echo virtual environment:
    echo "   
    sh scripts/build_pyvenv.sh
    source _work/.pyvenv/bin/activate
"
    echo Then re-run this script
    exit 91
elif [ ! "$which_python" = "$preferred_python" ]
then
    echo The Python virtual environment required by this script
    echo has been created but not activated.
    echo Run the following command to activate the virtual environment:
    echo "
    source _work/.pyvenv/bin/activate
"
    exit 92
else
    echo Running using Python virtual environment for interpreter
    echo $preferred_python
fi

while [ ! -z "$1" ]
do
    if [ "$1" = "--clean-generated" ]
    then
        cd _work
        rm -rf fuse_data tone_lt_data tone_mobile_data fender-device-manager-data
        cd ..
        shift
    elif [ "$1" = "--clean-all" ]
    then
        cd _work
        rm -rf reference_files fuse_data tone_lt_data tone_mobile_data fender-device-manager-data
        cd ..
        shift
    elif [ "$1" = "--no-dldir" ]
    then
        export DLDIR=
        shift
    elif [ "$1" = "--dldir" ]
    then
        export DLDIR=$2
        shift
        shift
    fi
done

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

if [ -d ./_work/fender_device_manager_data ]
then
    echo Using previously populated fender_device_manager_data
else
    time python moonshinewrangler/process_fender_device_manager_app.py
fi





