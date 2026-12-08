Take the picture, then create the files with

    tools/recipe_image.py photo.jpg recetas/principales/the_recipe.html

It keeps the centre square of the photo (so a 1:1 picture is best), scales it to 750x750 and writes:

- `the_recipe.webp`: the one shown in the page (around 50KB)
- `the_recipe.jpeg`: the one used for link previews (`og:image`)

It also prints the HTML to paste in the recipe. `--webp-quality` (70 by default) trades size for quality.
