#!/usr/bin/env python3
"""Create the pictures of a recipe from a photo.

    tools/recipe_image.py PHOTO RECIPE

PHOTO is any picture (it does not need to be square, the centre is kept).
RECIPE is the recipe page, e.g. recetas/principales/heura_al_oporto.html

It writes two 750x750 files next to each other in img/recetas/<category>/:

    <recipe>.webp  the one shown in the page
    <recipe>.jpeg  the one used for link previews (og:image), since not every
                   site that shows previews understands webp

and prints the HTML to paste in the recipe. Needs Pillow (pip install pillow).
"""
import argparse
import os
import sys

from PIL import Image, ImageOps

SIZE = 750
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("photo")
    parser.add_argument("recipe", help="e.g. recetas/principales/heura_al_oporto.html")
    parser.add_argument("--webp-quality", type=int, default=70)
    parser.add_argument("--jpeg-quality", type=int, default=85)
    args = parser.parse_args()

    # recetas/principales/heura_al_oporto.html -> principales/heura_al_oporto
    recipe = os.path.relpath(os.path.abspath(args.recipe), ROOT)
    recipe = os.path.splitext(recipe)[0]
    if recipe.startswith("recetas" + os.sep):
        recipe = recipe[len("recetas" + os.sep):]
    if recipe.startswith("..") or recipe.count(os.sep) != 1:
        sys.exit("RECIPE must look like recetas/<category>/<recipe>.html")
    if not os.path.exists(os.path.join(ROOT, "recetas", recipe + ".html")):
        print(f"warning: recetas/{recipe}.html does not exist (yet)", file=sys.stderr)

    out = os.path.join(ROOT, "img", "recetas", recipe)
    os.makedirs(os.path.dirname(out), exist_ok=True)

    image = Image.open(args.photo)
    # Phones store the rotation in the metadata, apply it
    image = ImageOps.exif_transpose(image).convert("RGB")
    # Keep the biggest centred square and scale it
    image = ImageOps.fit(image, (SIZE, SIZE), Image.LANCZOS)

    image.save(out + ".webp", quality=args.webp_quality, method=6)
    # Do not re-compress the jpeg when it is the photo we are reading
    if os.path.abspath(args.photo) != out + ".jpeg":
        image.save(out + ".jpeg", quality=args.jpeg_quality, optimize=True, progressive=True)

    for extension in (".webp", ".jpeg"):
        path = out + extension
        print(f"{os.path.relpath(path, ROOT)}: {os.path.getsize(path) // 1024} KB", file=sys.stderr)

    url = "/img/recetas/" + recipe.replace(os.sep, "/")
    print(f"""
In the <head>:

    <meta
      property="og:image"
      content="https://veganosapiens.com{url}.jpeg"
    />

After the <h1>:

        <section class="image-container">
          <img
            src="{url}.webp"
            alt="RECIPE NAME"
            width="{SIZE}"
            height="{SIZE}"
          />
        </section>""")


if __name__ == "__main__":
    main()
