@echo off
cd /d "e:\solo0607\project\ych-0517-1"
python verify_functionality.py > test_output.txt 2>&1
type test_output.txt
