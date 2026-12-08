// Original source: https://css-tricks.com/in-page-filtered-search-with-vanilla-javascript/

// Helper function to remove diacritics (áéíóú, ñ, à, ü...) so we can search
// for "atun" and match "atún", or "champinones" and match "champiñones"
function removeAccents(str) {
  return str.normalize("NFD").replace(/\p{M}/gu, "");
}

// Categories with more results than this can be split between columns
const MAX_UNSPLIT_CATEGORY = 10;

function search() {
  // Get all the recipes
  const recipes = document.querySelectorAll(".recipe-list li");

  // Get the search query
  let search_query = removeAccents(
    document.getElementById("search").value.toLowerCase()
  );

  // Loop through the recipes and hide those that don't match the search query
  for (var i = 0; i < recipes.length; i++) {
    let recipeText = removeAccents(recipes[i].innerText.toLowerCase());
    if (recipeText.includes(search_query)) {
      recipes[i].classList.remove("is-hidden");
    } else {
      recipes[i].classList.add("is-hidden");
    }
  }

  // Hide all the categories where all the recipes are hidden
  const categories = document.querySelectorAll(".recipe-list section");

  // If all li's are hidden, hide the section
  let biggestCategory = 0;
  for (var i = 0; i < categories.length; i++) {
    let visible = categories[i].querySelectorAll("li:not(.is-hidden)").length;
    biggestCategory = Math.max(biggestCategory, visible);
    if (visible === 0) {
      categories[i].classList.add("is-hidden");
    } else {
      categories[i].classList.remove("is-hidden");
    }
  }

  // While searching, a category is not split between two columns (unless it
  // still has so many recipes that its column would be much longer)
  document
    .querySelector(".recipe-list")
    .classList.toggle(
      "keep-categories",
      search_query !== "" && biggestCategory <= MAX_UNSPLIT_CATEGORY
    );
}

// When page loads, check if there's a search query and run the search function
document.addEventListener("DOMContentLoaded", function () {
  if (document.getElementById("search").value) {
    search();
  }

  // Clear button functionality
  document.getElementById("clearSearch").addEventListener("click", function () {
    document.getElementById("search").value = "";
    search();
  });
});
