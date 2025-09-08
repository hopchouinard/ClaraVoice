from setuptools import setup, find_packages

setup(
    name="clara-voice",
    use_scm_version=True,
    setup_requires=['setuptools_scm'],
    packages=find_packages(where="."),
    package_dir={"": "."},
)