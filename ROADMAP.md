
## ✅ Jump to page feature

The app should show in the interface the current page and the number of pages.
There should be the ability to jump to the specified page number by using the keyboard shortcut Ctrl+G.

## ✅ Pages should not overlap

~~In the current implementation pages overlap. The app should detect the height of each page and respect it, then show the next page just below the previous page.~~

Fixed: The app now correctly detects the height of each page (accounting for the 2x scaling) and positions each page below the previous one without overlapping.

## ✅ No gap between pages

~~Pages are no longer overlapping, but there's a gap/margin between them. Please make it so there is no gap.~~

Fixed: Removed the 10-pixel gap that was being added between pages to create a continuous view without margins.

## ✅ Fix 1-pixel gap during scrolling

~~Sometimes depending on scroll position there is visible 1-pixel gap between pages. It appears and disappears when scrolling.~~

Fixed: Implemented subpixel scrolling to eliminate the 1-pixel gap that could appear between pages during scrolling due to rounding errors. The scroll position is now tracked with fractional precision, allowing for smooth transitions between pages without visible gaps.

## ✅ The menu and the status bar should disappear when in fullscreen mode

Fixed: Modified the fullscreen toggle functionality to hide both the menu bar and status bar when entering fullscreen mode and show them again when returning to windowed mode, providing a cleaner and more immersive viewing experience.

## ✅ The app should exit when the "q" button is pressed

Fixed: Implemented the ability to exit the application by pressing the "q" key. The keyboard shortcut has been added to the documentation.

## ✅ The current zoom factor should be shown in percents in the status bar

Fixed: Implemented displaying the current zoom factor as a percentage in the status bar. The zoom information is updated whenever the zoom level changes and is shown alongside the page information.

## ✅ Remember last position for PDF files

Fixed: Implemented a caching system that remembers the last viewed position (page number and scroll position) for each PDF file. The positions are stored in ~/.cache/pdf-reader/ following the XDG Base Directory specification. Files are identified using a unique key generated from a partial hash of the first 1MB of the file content combined with the file size, ensuring reliable identification even if files are moved or renamed.

## Use QtPy with PySide6 instead of directly using PySide6

QtPy provides a compatibility layer and allows for writing more pythonic code by sticking more to popular conventions like naming methods using snake case style.
This may not be a good idea though, because PyQt supports Python only up to 3.11.
