"""Minimal setup.py so the project is importable as a package during tests."""
from setuptools import setup, find_packages

setup(
    name="telecompulse",
    version="0.1.0",
    packages=find_packages(exclude=["venv", "*.egg-info"]),
)
