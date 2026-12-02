
A simple desktop app for exploring trapezoidal wing geometry and basic flight performance.

Enter the wing dimensions and flight conditions to view the results in the Calculation, Analysis, and Report tabs.

Getting Started

Requirements: Python 3, Tkinter, and Matplotlib.

```sh
python -m pip install -r requirements.txt
python app.py
```

The calculation engine is written in C++. If the C++ library is unavailable, the app automatically uses the Python version.

Features

Wing area, taper ratio, mean aerodynamic chord, and aspect ratio

Wing loading and estimated stall speed

Atmospheric calculations using the ISA model

Charts and reports that can be saved as PDF or text files

Save and load input data in JSON format

This app is designed for educational and informational purposes and is not a certified aircraft design tool.
