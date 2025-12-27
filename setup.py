from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="github-health-checker",
    version="1.0.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="A command-line tool to evaluate GitHub repository health and maintenance status",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/github-health-checker",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Quality Assurance",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "gh-health=gh_health.cli:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["profiles/*.yaml"],
    },
)
