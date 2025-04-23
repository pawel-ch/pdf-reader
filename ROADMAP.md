## Optimize start time and memory usage

The app is slow to open PDF files. It should use lazy page loading to make it more responsible.

## Jump to page feature

The app should show in the interface the current page and the number of pages.
There should be the ability to jump to specified page number by using the keyboard shortcut Ctrl+G.

## Pages should not overlap

In the current implementation pages overlap. The app should detect the height of each page and respect it, then show the next page just below the previous page.
