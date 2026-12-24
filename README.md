# slida

<img width="400" alt="" src="https://github.com/user-attachments/assets/2e36f279-91d9-4f65-9c8f-fd8e6b179f7a" />

It's a QT slideshow application written in Python. It only does image slideshows, and it does them pretty much the way I want them.

Some nice features:

* Can optionally only show images that suit the window's aspect ratio
* Can zoom & pan around the images in what is apparently considered a Ken Burns-esque manner
* Can follow symlinks and recurse into subdirectories
* A bunch of kool transitions

## Installation

`pip install slida` or `pipx install slida` should do the trick.

## Usage

```
$ slida --help
usage: slida [-h] [--config CONFIG] [--version] [--interval INTERVAL]
             [--log-level {critical,fatal,error,warn,warning,info,debug}]
             [--smooth-transformation | --no-smooth-transformation] [--alt-direction | --no-alt-direction]
             [--animation {pan,zoom,variable,none}] [--max-zoom MAX_ZOOM] [--transition-duration TRANSITION_DURATION]
             [--transitions [{blinds,blur,circle,clockface,dbar,ddoor,fade,flash,hbar,hdoor,hflip,hslide,hwaterfall,plode,radial,size,spin,squares,vbar,vdoor,vflip,vslide,vwaterfall} ...]]
             [--landscape | --portrait | --respect-frame] [--await-scan | --no-await-scan] [--exclude [EXCLUDE ...]]
             [--hidden | --no-hidden] [--order {name,created,modified,random,size}] [--recursive | --no-recursive]
             [--reverse | --no-reverse] [--symlinks | --no-symlinks]
             [include ...]

options:
  -h, --help            show this help message and exit
  --config, -c CONFIG   path to config YAML file (will ignore the default ones)
  --version, -V         show version
  --interval, -i INTERVAL
                        how long to display each image, in milliseconds (default: 10000)
  --log-level, -ll {critical,fatal,error,warn,warning,info,debug}
                        default: info
  --smooth-transformation, --no-smooth-transformation
                        costs some extra CPU, but maybe it looks nicer? (default: False)

Animations/transitions:
  --alt-direction, --no-alt-direction
                        alternate zoom/pan direction (default: True)
  --animation, -a {pan,zoom,variable,none}
                        while showing an image (default: variable)
  --max-zoom MAX_ZOOM   max zoom factor relative to 'fit size' (default: 2.0)
  --transition-duration, -td TRANSITION_DURATION
                        time for transitions between images, in milliseconds (default: 1000)
  --transitions, -t [{blinds,blur,circle,clockface,dbar,ddoor,fade,flash,hbar,hdoor,hflip,hslide,hwaterfall,plode,radial,size,spin,squares,vbar,vdoor,vflip,vslide,vwaterfall} ...]
                        transitions between images (default: ['blinds', 'blur', 'circle', 'clockface', 'dbar',
                        'ddoor', 'fade', 'flash', 'hbar', 'hdoor', 'hflip', 'hslide', 'hwaterfall', 'plode', 'radial',
                        'size', 'spin', 'squares', 'vbar', 'vdoor', 'vflip', 'vslide', 'vwaterfall'])

Aspect ratio:
  --landscape, -l       only landscape-shaped images
  --portrait, -p        only portrait-shaped images
  --respect-frame, -r   only aspect ratios conforming to the current window

Files:
  --await-scan, --no-await-scan
                        don't start slideshow until all files have been scanned (default: False)
  --exclude, -e [EXCLUDE ...]
                        files/directories to exclude (default: [])
  --hidden, --no-hidden
                        include hidden files and directories (default: False)
  include               files/directories to include
  --order, -o {name,created,modified,random,size}
                        default: random
  --recursive, --no-recursive
                        go into subdirectories (default: True)
  --reverse, --no-reverse
                        reverse order (default: False)
  --symlinks, --no-symlinks
                        include symlinked files & directories (default: True)
```

## Keyboard shortcuts

* `Right arrow`: Next image
* `Left arrow`: Previous image
* `Space`: Pause/unpause slideshow
* `F11`: Toggle fullscreen
* `Escape`: Exit from fullscreen

## Animation

While an image is showing, it may be animated in different ways. Below, _fit size_ refers to the largest size the image can have while still fitting completely inside the window, and _fill size_ refers to the smallest size it can have while filling the entire window.

* `pan`: Render the image at _fill size_ or (_fit size_ * `max_zoom`), whichever is smaller, then pan it up/down or left/right.
* `zoom`: Start at _fit size_ and zoom to _fit size_ * `max_zoom`.
* `variable`: Automatically selects `pan` or `zoom` depending on the aspect ratios of the image and window.
* `none`: Don't animate, just display the image at _fit size_.

## Configuration files

A config YAML file will be looked for in the following locations, in order of priority:

1. Path indicated by `--config` (will cause the rest of the list to be ignored if found)
2. `slida.yaml` in the current working directory
3. `slida.yaml` in the user's config directory (e.g. `~/.config/slida/` on Linux)

If multiple config files are found, they will be merged so that arguments in a higher priority file will overwrite those in lower priority files.

All[^1] command line arguments in their long versions can be used in these files, with either hyphens or underscores. But since `landscape`, `portrait`, and `respect-frame` are mutually exclusive booleans, it probably makes more sense to set `aspect_ratio_style` to one of those as a string instead.

A sample config file is included as [`slida.sample.yaml`](./slida.sample.yaml).

[^1]: Except `config`, `help`, `version`, and the `no-*` inversions of boolean arguments, if we want to nitpick.

### File-only config

#### `transition_settings`

`transition_settings` can be used to send arbitrary directives to the different transition types, and is only available via the config files. These are the transition settings available at the moment:

* `hbar`/`vbar`/`clockface`/`hdoor`/`vdoor`/`plode`/`circle`
  * `softness` (int/float)
* `squares`/`hwaterfall`/`vwaterfall`
  * `softness` (int/float)
  * `square_size` (int)
* `spin`
  * `turns` (int)
* `blinds`/`radial`
  * `softness` (int/float)
  * `width` (int)

Example:

```yaml
transition_settings:
  squares:
    softness: 0.5
    square_size: 20
  spin:
    turns: 10
```

#### `context_menu_actions`

Use this to add extra actions to the right-click context menu. The command will be executed with the path of the currently viewed image as its sole argument. Example:

```yaml
context_menu_actions:
  - label: "Open in GIMP"
    command: gimp
```

## A note about ordering

To minimize startup time, Slida will scan image files in batches, and start the slideshow as soon as the first batch (which may be max 100 images) is ready. However, this means that if there are more than 100 images, the `--order` setting will not work as expected until all of them have been have been scanned (for reference: scanning ~30,000 images takes a little over 5 seconds on my Thinkpad T470s). If this is a total dealbreaker, the `--await-scan` setting is your friend.
