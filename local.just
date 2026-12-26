# Recipes for this repository only. The shared justfile imports them.

# Clone the tools that keep their own repository
clone-external:
    mkdir -p external
    [[ -d external/rice-converter ]] || git clone https://github.com/JoeChala/rice-converter external/rice-converter
