#!/bin/sh
g++ -O2 -shared -fPIC wingcalc.cpp -o libwingcalc.so && echo "OK: libwingcalc.so"
