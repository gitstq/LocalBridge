#!/usr/bin/env python3
"""Build script for LocalBridge."""
import os
import sys
import shutil
import subprocess

def clean():
    """Clean build artifacts."""
    dirs = ["build", "dist", "*.egg-info", "__pycache__"]
    for d in dirs:
        for path in os.listdir("."):
            if path.endswith(".egg-info") or path in dirs:
                p = os.path.join(".", path)
                if os.path.isdir(p):
                    shutil.rmtree(p)
                    print(f"  Removed: {p}")
    # Clean __pycache__ recursively
    for root, dirs, files in os.walk("."):
        for d in dirs:
            if d == "__pycache__":
                shutil.rmtree(os.path.join(root, d))
                print(f"  Removed: {os.path.join(root, d)}")

def build():
    """Build the package."""
    clean()
    print("Building LocalBridge...")
    subprocess.run([sys.executable, "-m", "build"], check=True)
    print("Build complete!")

def install():
    """Install in development mode."""
    print("Installing LocalBridge in development mode...")
    subprocess.run([sys.executable, "-m", "pip", "install", "-e", "."], check=True)
    print("Install complete!")

def test():
    """Run tests."""
    print("Running tests...")
    subprocess.run([sys.executable, "-m", "pytest", "tests/", "-v"], check=False)

def lint():
    """Run linting."""
    print("Running linting...")
    subprocess.run([sys.executable, "-m", "pylint", "localbridge/"], check=False)

if __name__ == "__main__":
    commands = {
        "clean": clean,
        "build": build,
        "install": install,
        "test": test,
        "lint": lint,
    }

    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        print("Usage: python build.py [command]")
        print(f"Commands: {', '.join(commands.keys())}")
        sys.exit(1)

    commands[sys.argv[1]]()
