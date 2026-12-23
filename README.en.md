# StatForge

[简体中文](README.md)

StatForge is a Windows desktop application for manufacturing and quality analysis. The interface is in Simplified Chinese. It processes CSV and Excel files locally and exports PNG, PDF, SVG and CSV results.

Choose **过程能力** (process capability), click **载入当前模板** (load sample), then **单项出图** (one report). The nine synthetic datasets cover box plots, individual value plots, capability analysis, I-MR and Xbar-R charts, crossed Gage R&R, Pareto charts, one-way ANOVA and simple linear regression.

![Example capability report](docs/cap.png)

The default estimator uses the same sample standard deviation for within and overall variation, so Cpk equals Ppk. Choose a suitable estimator for your sampling design. The example limits are fictional.

On Windows x64 with Python 3.13 and Tk, install requirements.txt in a virtual environment. Run python app.py to start, python app.py --smoke-test to check the UI and exports, or python -m PyInstaller StatForge.spec to build the executable. Keep the shipped samples unchanged for builds. Do not include production data in bug reports.

No open-source license has been selected.
