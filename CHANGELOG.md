# Changelog

## Unreleased

- **Several files open at once**: tap a file's name in the title bar to open another beside it, from
  the recent files or a folder. The same list then goes from one open file to the next, each as it
  was left, and closes one or all of them. Back goes to the file looked at before.
- A slide's table with formulas shows each cell's own words. Every cell with a formula showed the
  top of the same picture, cut off.
- A slide's shapes are drawn as PowerPoint defines them. Triangles, arrows, braces, pies and others
  could come out bent or stretched, and 13 kinds, such as a funnel, were left out.
- Connectors in a flowchart turn and curve where they should, and a line's arrowhead ends where the
  line does. Curved ones were drawn straight, and some corners turned the wrong way.
- Text in a slide's shapes, text boxes and tables keeps its margins, and fits inside a diamond or an
  oval. It used to start at the very edge.
- Text that a slide turns to run up or down the page does, in shapes and in table cells.
- A slide whose text has formulas in it shows that text. Some came out blank under their title.
- Pictures and shapes behind an empty part of a text box on a slide show through it, where the box
  hid them.
- Slides laid out by PowerPoint's Designer have their own background. Many were painted over in one
  of the theme's bright colours.
- Lines and paragraphs on a slide stand as far apart as the presentation says. They were packed
  tight, so text could end up behind a table or picture placed below it.
- Spaces and tabs used to line up words on a slide keep their width. A run of them came out as one
  space.
- A table cell with no fill on a slide shows the slide behind it, and a round gradient background is
  drawn round.

## 2.16 (2026-12-28)

- Slides come in the order the presentation gives them. A deck whose slides had been moved could
  show them in their old order.
- A slide's number is its place in the presentation. It was the number saved in the file, so a slide
  that had been moved could show its old one.
- Rounded and snipped corners on a slide's wide or tall shapes keep their shape, where they were
  stretched along it.
- Text typed into a slide's layout or master, such as a footer, is drawn. It was left out unless
  PowerPoint had marked it.
- A slide's combo chart, columns with a line or an area, draws them all. Only the last was drawn,
  so the columns were left out. A line on an axis of its own gets that axis on the other side, a
  line runs on across an #N/A and leaves a gap at a blank cell as PowerPoint draws it, and a tap
  on a point of the line shows its value.
- A long sheet whose text wraps opens sooner and scrolls with shorter pauses.
- An `.xls` that is only the cover of a web page saved from Excel, its sheets in a folder left
  behind, says so. It showed a few cells of code.
- **Clear all recent files at once**, with the button beside the Recent files heading. It asks
  first and offers Undo, and the files themselves stay where they are.
- **Password-protected spreadsheets open**: an `.xlsx`, `.xlsm`, `.xlsb` or `.xls` that needs a
  password asks for it, as a PDF does, and a wrong one can be tried again. Gander used to say only
  that the file was protected (thanks @yeahnowhere). An `.xls` that is protected but needs no
  password in Excel opens without being asked about.
- Links work in a PDF that needs a password. A tap on one did nothing.
- Searching a PDF for a pasted or swiped word goes to the first place it is found. The count said
  1 of however many while the page stayed where it was.
- Scrolling through a PDF with the search bar open stays where you put it. It could jump back to
  the word found each time another page came in.
- A saved web page or a book with a stylesheet for printing no longer has it used on screen, where
  it could hide part of the text.
- Greek letters and signs such as ≤ that a Word document takes from the Symbol font are drawn as
  themselves, where most came out as a bullet.
- Numbers in a sheet that end in a half are rounded as Excel rounds them: 2.675 shown to two places
  is 2.68, where it was 2.67, and -2.5 shown to none is -3.
- A number too wide for a merged cell, or for one that wraps or fills, shows as ###. It was cut or
  broken across lines, so 1,234,567.89 could read 1,234. A date still wraps
  between its words. Long text set to fill its cell no longer runs over the next one.
- A CSV opens in the encoding it was saved in, so euro signs, curly quotes and Cyrillic from Windows
  come out right. One with decimal commas is split at its semicolons, and one whose first heading is
  TABLE_NAME no longer opens empty.
- Tapping a CSV's cell shows what the file has. Under 1,5 it also said 15, and under 3/4 a date.
  Numbers in other sheets show Excel's 15 digits.
- A number format with a condition, such as `[Red][<50]0;[Blue]0`, takes the right colour.
- Conditional formatting is right for times of day, workbooks that count dates from 1904, weekend
  rules with WEEKDAY, rules over several ranges and comparisons with an error.
- A sheet with a data bar in a colour Gander can't work out opens. It said it could not be opened.
- Find counts a word once where text runs on past frozen columns. It was counted twice.
- Rows and columns frozen while a sheet was scrolled are the ones held. The first ones were held
  instead.
- Pictures and charts stay on their rows when wrapped text above makes rows taller.
- A sheet set to hide its zeros hides them.
- Black text stays black in a workbook whose own text is coloured, and an `.xls` whose own text is
  coloured shows it.
- A negative time in a workbook that counts from 1904 is shown. Its cell was empty.
- A chart with no title is no longer named after its axis.
- 12 pt text in a `.doc` is drawn at 12 pt, where it took the size of the document's Normal style.
- Each section of a `.doc` is drawn on its own paper, with its own margins, header and footer.
  Every page took the first section's, and a landscape page was drawn upright.
- Text in a `.doc` runs on after a continuous section break, as before columns, where it started a
  new page.
- Links in a `.doc` or `.rtf` work: a tap on a website, an email address or a phone number offers
  to open it. It did nothing.
- Lists in a `.doc` count as Word counts them: one restarted at 1 starts again, one given another
  format shows it, and legal numbering reads 1.1, where it read I.1.
- A footnote in a `.doc` marked with a star or a dagger keeps its words, which were missing.
- Hebrew and Arabic paragraphs in a `.doc` are aligned and indented on the side they should be,
  where many were on the opposite one.
- A character style in a `.doc` changes only what it sets. A bold one could change the font, and
  one at 10 pt did nothing.
- Text after an index entry inside a `.doc` field is shown, where the rest of the field was hidden.
- Word 95 files no longer show field codes such as `PAGE` in their text, and keep their line breaks.
- Tables in a `.doc` or `.rtf`: a row that starts further right is drawn there. In a `.doc`, a page
  break inside a row no longer splits its cells over two pages, and shading set on some of a row's
  cells is drawn.
- 12 pt footnotes in an `.rtf` are drawn at 12 pt, where they were 10, and Monotype Corsiva no
  longer falls back to a typewriter face.
- In an `.odt`, a superscript that was taken off sits on the line, and a picture set to the outside
  keeps its gap from the text.
- A `.ppt` outline shows slide numbers and leaves out custom dates, both of which were a star, and
  keeps the bullet of a paragraph that only recolours it.
- A damaged Word file whose page numbers in letters start in the billions opens, where it failed.
- Next and Previous in a PDF search show the word found while you are zoomed in. It could be off the
  screen, above, below or to the side.
- A document ends where the keyboard begins while you search it, so the word found is shown above the
  keyboard. It could be behind it, and the last lines of a document always were.
- A link to a heading in a PDF shows the heading while you are zoomed in, where it could land above
  what the screen showed.
- A PDF of slides is sharp all over the screen when zoomed in a little. The third slide in view
  stayed soft.
- Jumping about in a long PDF uses less memory: a page left before it had arrived is let go.
- A slide deck that takes more than 20 seconds to arrive opens. A message that it could not be shown
  stayed over its slides.
- Search finds a word with an accent however the file writes the accent, in every format. PDFs
  already did.
- "Back to top" links in a saved web page work, and so do links to a place with a percent sign in its
  name.
- A line with an arrowhead at its end in a `.dxf` is drawn thin with the arrowhead on it, where the
  whole line was as wide as the arrowhead.
- Filled shapes that overlap in a `.dxf` no longer have a hole where they do.
- 2 1/2 in a `.dxf` note reads as that, where it read 21/2, and a tab no longer shows as `^I`.
- A block on a layer that is off in a `.dxf` still shows its parts on other layers, a table with cell
  margins keeps its size, and a hatch of dots alone is fitted to the screen.
- A note with a leader line in a `.dxf` is drawn level. The size of its arrowhead was taken as an
  angle, so it could stand at a slant or upside down.
- A recording or track whose name has no extension, or one Gander doesn't know, opens in the audio
  player with its lock screen controls, and is marked AUD in a folder. It opened as a video with a
  black screen.
- Two texts shared to Gander one after the other each keep their own. Share and Save a copy in the
  first gave the second's text, or failed once the second was closed.
- A picture, video or PDF changed under the same name gets a new thumbnail in its folder's list,
  where the old one stayed.
- A PDF or video with no extension on its name gets its thumbnail in a folder's list.
- Photos can be swiped through, and a Markdown file's pictures are drawn, in folders from apps that
  can't tell Gander where a file is. Each photo came alone and the pictures were missing.
- A Markdown file that arrives with no extension is drawn, where its source was shown.
- Newest and Largest list files of the same date or size from A to Z, where they ran from Z to A.
- Choosing another name encoding inside a folder of a zip goes back to the start of the zip's list,
  where it could land partway down.
- A folder whose app could not give its name at first gets it once the app answers, where a code
  stood in for it until Gander was reopened.
- The progress bar stays up until every copy being saved is done, where the first to finish hid it.

## 2.15 (2026-12-20)

- A `.dxf` sent through WhatsApp opens as the drawing. WhatsApp can pass one on without `.dxf` on
  its name, and Gander showed the text inside it (thanks @raunak-1703). An `.stl` that arrives
  with neither its name nor its type opens as the model in the same way.
- **Old PowerPoint files open**: a `.ppt`, `.pps` or `.pot` from PowerPoint 97 to 2003 opens as an
  outline, each slide's title, text and pictures in order with its speaker notes, without the
  slide's layout. A note at the top says so, with Open in another app for an app that draws the
  slides. Gander used to ask for these to be saved again as `.pptx`. A `.pptx` that was renamed
  `.ppt` opens as the slides it is, and a `.pot` that is a translation template opens as text.
- Slides draw their Windows metafile pictures, WMF and EMF, the format of many diagrams pasted
  from older programs and of formulas made with Office's old equation editor (#100, thanks
  @raunak-1703). Each was a box saying it could not be shown. On a phone whose Android System
  WebView is older than version 80 they keep the box.
- So do Word documents, `.doc`, `.odt` and `.rtf` files and sheets, where each was a box or a
  broken picture. A formula from the old equation editor in a Word document, which was left out
  altogether, is drawn too.
- An object a deck from PowerPoint 2007 keeps, such as an equation or a chart pasted from Excel,
  is drawn from the picture the deck keeps of it, where it was left out with nothing in its place.
- Formulas a deck keeps as white pictures that PowerPoint shows darkened are drawn dark, where
  they were white on a white slide and could not be seen (#100).
- A cropped picture in a slide shows only the part kept, where it was drawn whole and squeezed
  into its frame, so a slide could show a table twice (#100).
- A picture's brightness and contrast are drawn as PowerPoint draws them, so a scan cleaned up
  in PowerPoint shows a white ground and a washed out picture stays pale.
- Shapes in a group that was moved or resized are drawn where the group puts them, where lines
  in many older decks' designs were left out or out of place. A thin red outline that framed
  slides with grouped shapes is gone.
- Bar charts in slides are drawn as the deck lays them out: bars running across, stacked, or
  stacked to 100% (#106, thanks @PohpeDJH). Each was drawn as columns side by side, under a
  switch between side by side and stacked that no deck has. A bar chart with an empty cell keeps
  its categories in order.
- A name with an ampersand in a slide's chart, such as "R&D", is drawn as it is, where it read
  `R&amp;D`.
- The box a tapped bar, point or slice opens in a slide's chart shows its names as they are. A
  deck made to do harm could use one to put its own markup and styles over the page.

## 2.14 (2026-12-13)

- **CAD drawings open**: a `.dxf`, the file CAD programs, laser cutters and CNC machines
  exchange, opens as the drawing, fitted to the screen, in its own colours, with its text,
  hatching, dimensions and blocks. Pinch to zoom, drag to move, and double tap to zoom in and
  back out. The size of the drawing is shown underneath, in its unit where the file gives one.
  It follows the phone's light or dark theme, as CAD programs draw on a light or a dark sheet.
- **Save a copy** no longer writes into a file that is already there. Android's save screen lets
  you pick one and confirm replacing it, which could leave that file damaged while Gander said the
  copy was saved. Gander now says a file with that name already exists and leaves it as it was.
- Once a copy is saved, Gander says where it went: "Copy saved in Download", say, by the folder's
  name as the save screen showed it, or the app that keeps it, such as Drive.
- Every document now reopens where you left it, not only PDFs and books (#92, thanks
  @BenjaminSk-04). A Word document opens at the page you were on. A text, Markdown, web page,
  `.odt`, `.rtf` or `.doc` file opens at the line that was at the top of the screen, a slide deck
  at its slide, and a spreadsheet on its sheet, scrolled down to where you were. As with a PDF, a
  document you read to the end starts from the top again.
- Opening files from a folder no longer pushes a file you picked out of Recents, which then had to
  be picked again. When the list is full, the oldest file from a folder makes room first, as it
  can always be opened from its folder.
- Tapping Next file or Previous file twice in quick succession opens one file, not two viewers
  stacked one over the other.
- Selecting photos in a folder, Delete stays dimmed while none is selected after you switch away
  from Gander and back, rather than looking as if it could be tapped.
- Next file and Previous file also work in a folder added from an app whose storage can't tell
  Gander which folder a file is in, where they were missing, when the file is opened from the
  folder's list.
- A document that has opened stays open if something goes wrong on its page afterwards. Gander
  used to put "Something went wrong while rendering" over it and take away Search, Night mode and
  Print, though the document was still there to read.
- In Markdown, a very long formula line with words after its closing `$$` or `\]` stays in its
  paragraph, rather than being drawn as a formula of its own without them.
- In Markdown, two formulas on one line, as in `$$a$$ and $$b$$`, are drawn as two. They were
  read as one formula from the first `$$` to the last and shown in red.
- A Markdown formula written between `\[` and `\]` on the lines just under a line of text, with no
  blank line between, is drawn as a formula. It used to show as its TeX in square brackets, as in
  "[ E = mc^2 ]".
- A slide number with words after it, as in "Page 3 of 10", shows in its place. Gander drew it
  at the end of the line, so the slide read "Page  of 103".
- In a spreadsheet, tapping an empty cell that the text of the cell beside it runs over selects
  the cell you tapped, as Excel does. It selected the cell the text belongs to instead.
- A crafted spreadsheet, Markdown file or slide deck can no longer put its own markup or styles
  over the viewer's page. A cell's formatted text keeps its bold, italics, underline, strike
  through, superscript, subscript, line breaks and size, and nothing else.
- A small crafted file can no longer hold a spreadsheet, a Word 97 document or a CAD drawing
  still for seconds, and neither can a hatch in a drawing that repeats it thousands of times.
- A spreadsheet with a merged cell tens of thousands of rows tall is no longer drawn all at once,
  which could take ten seconds.
- A folder Gander can't read says so, where it said there was nothing to show, and is read again
  the next time you open it.
- Save a copy no longer holds the viewer still while a cloud app works out how large the file is.
- With Android System WebView older than 87, a spreadsheet's pictures, charts and text boxes sit
  where the sheet puts them, rather than all at its left edge.
- In a web page, tapping a link inside a drawing (SVG) to another file no longer leaves a blank
  page in place of the document. It does nothing, as other links to files do, and one to a place
  further down the page goes there.

## 2.13 (2026-12-06)

- Scrolling down a document takes the clock away with the title bar, and the Back, Home and
  Recents buttons if your phone shows them, so the page fills the whole screen; they come back
  with the title bar as you scroll up (#90, thanks @OrwinZavaleta). Turned sideways, the page also
  runs into the strip beside the camera. A swipe in from the edge of the screen shows them for a
  moment. With gesture navigation the handle stays, so one swipe still goes back.
- Web pages saved as `.html` or `.htm` open as pages, the way a browser shows them, rather than
  as their code (#93, thanks @sonichy). Their scripts don't run and nothing is fetched from the
  internet, so a picture or font kept on a website is missing. Pictures kept beside the page
  show when it was opened from a folder added in Gander.
- **Show as text** in the menu shows a web page or a Markdown file as the text it is written in.
  Tap it again to go back.
- Tapping a link to a website, an email address or a phone number in a document now asks
  whether to open it, showing the whole address, with Open, Copy address and Cancel (#91,
  thanks @sonichy). Open hands it to your browser, mail app or dialer; nothing opens without
  that. This works in PDFs, Markdown, web pages, Word, OpenDocument text, slides and books,
  where a link used to do nothing or show only its address to copy.
- A link in a PDF to another place in it, such as a contents page or a footnote, goes there.
- A long line in a Markdown file's code block wraps to fit the screen, as a text file's lines
  do, rather than running off the side to be scrolled to (#97, thanks @sonichy).

## 2.12 (2026-11-29)

- Markdown files draw their formulas, where the TeX showed as written (#83, thanks @26heij).
  A formula can sit between `$$` or `\[ \]` on lines of its own, between `$` or `\( \)` within
  a line, or in a `math` code block, as GitHub, Obsidian and ChatGPT write them. A price written
  with a dollar sign stays text.
- A file opened from a folder you added in Gander shows in Recent files, where only files opened
  with Open a file did (#82, thanks @BenjaminSk-04). Removing the folder takes its files out of
  Recent files, and removing one from Recent files leaves it in its folder. A photo opened from
  Recent files this way swipes to its folder's other photos, as it does from the folder.
- A folder you added in Gander can be searched by name: tap the search button at the top and
  type, and the list keeps the files and folders whose names hold what you typed, whatever its
  case or accents (#80, thanks @BenjaminSk-04). The search looks in the folder you are in, not
  the folders inside it, and Back closes it.
- A folder can be sorted by Type, from Sort by in its menu, which puts its files together by
  extension and then by name (#77, thanks @XZY123lol for passing it on from dam108 on 4PDA).
- The scroll thumb at the side of a document is one size on every document, so a back swipe
  from that edge is stopped only where the thumb sits (#84, thanks @ravig0swami). It was as tall
  as the share of the document on screen, half the screen or more on a short PDF, and grew and shrank
  as a spreadsheet was zoomed.
- A presentation that takes a while to open shows "Rendering slides…" until its slides appear,
  where a loading bar stood at 1% the whole time (#85, thanks @sourcetf). The bar could not move,
  since the slides are all read in one go, so it is gone.
- A doughnut chart in a presentation is drawn, where a box said it could not be shown (#86,
  thanks @AdityaOak2026). Pie and doughnut charts name their slices by their categories, where
  they were numbered from 0, in the presentation's own colours, with the labels it asks for.
- Spreadsheets have Night mode, from the menu as PDFs and Word documents have it, where a sheet went
  dark with the phone's dark theme and had no way to stay white (#87, thanks @georgimutafchiev-hub).
  A sheet keeps its own colours until Night mode is on, whatever the phone's theme.
- A file opened from a folder you added in Gander has Next file and Previous file in its menu, which
  open the files either side of it in the order the folder is sorted in, without going back to the
  folder (#87, thanks @georgimutafchiev-hub). Photos, zips and files Gander can't open are passed
  over, and photos still swipe through their folder. A video or a track uses the player's own
  previous and next buttons for this, which before went back to the start and did nothing.
- Presentations, Markdown files and text files can be printed, a slide to a sheet, and Markdown
  and text come out black on white from a phone in dark mode.
- A file Gander can't show gets the same card as every other message, with an Open in another app
  button, where it was a card filled red, and Search, Night mode and Print leave the menu since
  there is nothing for them to act on. A file of a format Gander doesn't know has no Search until
  View as text has shown it.
- The line saying a PDF's password didn't work can be read on a phone in dark mode, where it was
  dark red on the dark card, and the password field goes dark with the card.
- Folders show a folder in place of the letters DIR, and TalkBack says "folder" after a folder's
  name. While Delete for good is on, the Delete button shows a bin with a cross and says Delete for
  good, so it is plain before tapping which of the two it does.
- Sort by's choices are marked in Gander's colour, as Filter's are, where they were blue.
- A to-do list in a Markdown file shows each item's checkbox where its bullet would be, as GitHub
  shows it, where the item had a bullet and then the box (#89, thanks @sonichy).

## 2.11 (2026-11-24)

- Videos and audio in a folder you added in Gander can be deleted as photos can, from the
  folder's list: hold one down or use Select files in the menu, pick photos, videos and audio
  together, and Android asks once for all of them and keeps them in its bin for 30 days. Other
  files, such as PDFs and documents, can't be picked, because Android's bin takes only photos,
  videos and audio (#75).
- Delete for good, in the menu of a folder you added, makes Delete ask Android to delete the
  photos, videos and audio outright instead of moving them to its bin, which keeps them on the
  phone for 30 days and which only some gallery apps can empty. Android still asks first, once
  for all of them, in the folder's list and in the viewer alike (#75, thanks @0xlne).
- Night mode works in .doc, .odt and .rtf files too, as it does in Word's .docx: the page goes
  black and the text light, colours keep their hue, and photographs are left as they were, where
  these stayed white paper with night mode on.
- Text size, in the menu, now sizes a text file, code, subtitles and Markdown as well as a book,
  and the lines rewrap to fit the screen at the larger size. It is the same size a book takes.
- A GIF, AVIF, ICO or SVG has no Search button, since there are no words in it to find; even
  an SVG's text was never found.
- Contents, in the menu, lists a PDF's own contents, the outline some PDFs carry and some apps
  call bookmarks, and a Word document's headings, with the page each entry is on and the one you
  are in marked. Tap one to go to its page (#79, thanks @asgsdbrseg).
- A book's Contents is the same full-screen list as a PDF's and a Word document's, from the
  menu, with the chapter you are in marked. The button at the top of a chapter has gone, as the
  menu is where Contents is for every kind of document.

## 2.10 (2026-11-15)

- Several photos in a folder you added in Gander can be deleted together, with one prompt from
  Android for all of them, where each photo brought the prompt up again (#75, thanks @0xlne).
  In the folder's list, hold a photo down to start selecting, or use Select photos in the menu,
  then tap the photos to delete and the bin in the title bar. In the viewer, Select photos in the
  menu turns the title bar into a count with a button that selects the photo on screen, so you
  can swipe through a folder selecting as you go, and the bin then deletes them all. Back ends
  selecting. As before it works from Android 11, for photos on the phone's own storage, and
  Android keeps them in its bin for 30 days.
- A text file saved in an older encoding, as Windows saved Chinese, Japanese, Korean, Russian
  and Western European text before UTF-8, opens in that encoding, where it came out as garbled
  characters and a large one took twice as long to show. Greek, Turkish and Central European
  files are read so on a phone set to that language (#78, thanks @Allureglorious).
- Search in a PDF finds a word the file keeps in two pieces, as some do where a ligature such as
  "fi" sits or the font changes inside the word, where it found nothing. It also finds a word
  whose accents the file keeps apart from their letters, and a Chinese word the file spells with
  a look-alike character.
- Search in a PDF finds a Thai word, where it found nothing, and the highlight on a word whose
  accents the file keeps apart from their letters reaches the word's last letter. PDFs are now
  drawn by pdf.js 6.5.438, up from 6.3.289.
- A search highlight in a PDF sits on the word it found in Turkish text, where every capital
  dotted İ before the word moved it one letter to the right.
- A long file name in a folder's list takes up to two lines, and one longer than that loses its
  middle, so a folder of books named by author still shows each title and its year, where a name
  had one line and kept little more than the author (#77, thanks @XZY123lol for passing it on
  from 4PDA).
- A .doc that Word saved as a single XML file, as some systems hand out their records, opens as
  a Word document, where Gander said it was not an OpenDocument file and showed nothing.
- On a phone set to a larger font size, a search in a PDF marks the words it found, where it
  marked a spot beside each, a whole word off in Persian or Arabic. Selected text is shaded over
  the words too, where the shading ran past them.

## 2.9 (2026-11-08)

- A photo opened from a folder you added in Gander swipes to the folder's other photos, in the
  order you sorted the folder in Gander, by name, date or size, and a readout says which photo of
  how many it is (#75, thanks @0xlne, and #71, thanks @DEWE-ex). Opened with Open a file, from
  Recents or from another app, a photo still opens alone, since Android then shares only that one
  file with Gander.
- A photo opened from a folder you added in Gander can be deleted with the bin in the title bar,
  from Android 11 (#75, thanks @0xlne). Android asks first, in its own prompt, then moves the photo
  to its bin, where it can be restored for 30 days, on a Samsung phone from Gallery's Recycle bin,
  and the next photo shows. Gander still only reads the folder. A photo in a folder with a .nomedia
  file in it can't be deleted this way, since Android doesn't list it as a photo.
- A PDF can be pinched smaller than the screen, down to a quarter of its width, so its pages
  show as one column of small pages to find a place by, where a pinch stopped at the page's
  width. Pinch out to bring them back to the screen's width, and again to zoom in past it as
  before. A double tap on the small pages brings them back to the screen's width about the
  place tapped. A document reopens at the screen's width (#52, thanks @XZY123lol).
- A presentation full of photos needs much less memory to open, where on a phone with little
  memory it could stop the viewer with an error (reported in a Play review). The slide reader
  now writes out each picture in one go rather than a few characters at a time.
- An old PowerPoint slide show (.pps) or template (.pot) now says it opens once saved again as
  .pptx, as a .ppt already did.
- A photo or a track has its title bar over it in the dark, as a video does, and a tap on the
  photo, or on the track's screen around its buttons, hides the title bar and the phone's bars.
  Another tap brings them back (#71, thanks @DEWE-ex).
- A photo can be turned a quarter turn at a time with Rotate, and stays turned while the viewer
  is open. The file itself is left as it is. Rotate is in the title bar, or in its menu where
  Share and Delete fill the bar. Pictures that move, such as GIFs, and SVG drawings can't be
  turned (#71, thanks @DEWE-ex).
- In a Word document, a tab on a line just below a picture the text wraps around, such as a
  logo at the top of a form, now reaches its tab stop. Since 2.7 it could fall short, with the
  text after it out of line with the rows below, when the paragraph beside the picture grew by
  a line as its own tab was lined up.
- PDF pages are sharper at the screen's width, as a PDF opens. A page is now drawn with twice
  the screen's pixels and scaled down to fit, where it was drawn with about as many and came out
  soft, most of all on phones with a 720p screen (reported in a Play review). Zoomed in, the part
  on screen is drawn again at the zoom, from the same point as before.
- A tap on the right of a book's page moves it on by a screen less a line, so the line it ended
  on is the first you see, and a tap on the left moves it back, as in a reading app (asked for
  in a Play review). In a book read right to left the sides swap, as Previous and Next do. At the
  end of a chapter a tap on the right goes on to the next one, and at the start of one a tap on
  the left goes back to the end of the chapter before. A tap on a link, or in the middle third of
  the page, does what it did.

## 2.8 (2026-10-31)

- The home screen now says how to open a file from your file manager, with Open with > Gander,
  which only About said before: under the first screen's two buttons, and at the end of the list
  once you have files or folders.
- About lists every kind of file Gander opens, with every extension, on a new File types page.
  It used to name only documents, spreadsheets, slides and photos (#61, thanks @sonichy).
- A Markdown file opened from a folder you added in Gander shows the pictures it includes from
  inside that folder, such as a README's screenshots, where it showed a broken picture (#62,
  thanks @sonichy). Opened with Open a file, from Recents or from another app, it still shows
  none, since Android then shares only that one file with Gander. Pictures from the web still
  don't load, since Gander has no internet access. A logo a README marks for GitHub's light or
  dark theme shows in that theme only.
- A photo from a cloud app such as Google Drive opens at once, where the viewer froze until the
  app had downloaded it.
- With Android System WebView turned off or part way through an update, a document shows a card
  saying so, with Reload, where Gander stopped.
- A crafted Markdown file can no longer stall the viewer. Markdown is drawn by marked 18.1.1, up
  from 15.0.12, and needs Android System WebView 93, up from 92.
- Text shared into Gander is deleted when you close the viewer, and removing a folder removes its
  thumbnails.
- The APK no longer carries a list of its libraries encrypted so that only Google can read it,
  which F-Droid flags.
- A double tap zooms smoothly far down a long document, where the page jumped up and down as it
  zoomed.
- Spreadsheets show their colours: filled cells, rows and columns, and coloured, bold, italic,
  underlined or struck-through text, where every cell was drawn plain. In dark mode light fills go
  dark and dark ones light, each keeping its colour, and text on them stays readable. An .xlsb or
  .ods file is still drawn plain.
- Conditional formatting shows: cells highlighted by a rule, colour scales, data bars, top and
  bottom values, duplicates, and rules written as simple formulas. Icon sets, dates relative to
  today and formulas over a range still don't.
- A range formatted as a table shows in its style, with its header and stripes.
- Pictures in a spreadsheet show where the workbook puts them, and so do text boxes. A chart shows
  as a box with its title, where it would be, since Gander can't draw charts yet.
- Spreadsheets look as they do in Excel: column letters and row numbers, columns and rows as wide
  and tall as the workbook makes them, its fonts, borders and alignment, wrapped and turned text,
  and text running on over empty cells beside it. Frozen rows and columns stay on screen, hidden
  rows, columns and sheets stay hidden, and the tabs are at the foot of the screen. A workbook
  opens on the sheet it was saved showing, where Gander always opened the first.
- A spreadsheet opens at a size you can read, where it opened zoomed out with its text too small
  to read. Pinch or double tap to zoom; the letters, numbers and frozen panes stay in place.
- Tap a cell to see all of it in a bar above the tabs, with its formula or value, note and link,
  and to copy it. Back closes the bar.
- Numbers a workbook shows in red, such as losses, show in red. A number too wide for its column
  shows with fewer decimals, as a power of ten such as 1.2E+08, or as ###, as in Excel, where its
  first digits were cut off.
- A CSV's columns are as wide as their text.
- With your phone set to light, the menu over a PDF or Word document can be read again once night
  mode is off, where on Android 14 and newer it kept night mode's dark background under dark text.

## 2.7 (2026-10-25)

- A Word file saved by WPS Office, LibreOffice or Google Docs now opens as pages, with the page
  readout and Go to page, where Gander showed it as one long sheet (#55, thanks @BenjaminSk-04,
  who sent a file). These apps don't save where their pages end, as Word does, so Gander works it
  out from the page size: a page ends between paragraphs, between table rows or between the lines
  of a long paragraph, keeps a heading with the text after it where the file asks for that,
  draws a table's header rows again on the next page, and leaves room at its foot for its
  footnotes. Page numbers in the footer count these pages. A break can land a little away from
  where the app that saved the file put it, since the phone's fonts differ from that app's.
- A Word file with a footer prints one sheet per page. Each footer printed on a sheet of its own,
  so six pages took twelve sheets, and a full page could send its last line to a sheet of its own.
  A page that runs a little past its paper, as a page set in the phone's fonts can, prints on one
  sheet too.
- A tab in a Word file takes the text after it to its stop. On newer phones tabs were lined up
  after the pages were fitted to the screen, which left them about a tenth short. A dotted tab
  that ends a line, as in a table of contents without page numbers, draws its dots to the stop,
  where they ran past the margin on a line of their own. A file with thousands of tabs no longer
  freezes for seconds as it opens: each tab laid the page out again.
- Footnotes in a Word file are numbered through the document, as Word numbers them. A file drawn
  in pages started each page's notes again at 1.
- A Graphviz graph saved as .dot opens as text, where Gander took it for a Word template and said
  it couldn't read it (#58, thanks @IsakTheHacker). Word 97-2003 templates, which end in .dot
  too, still open as documents, and a .gv no longer says "unknown format" under its name.
- A Word file that isn't set for different odd and even pages shows the same header and footer on
  every page, as Word does. Gander drew the file's unused even-page header and footer on every
  second page. Word files are now drawn by docx-preview 0.4.1, up from 0.4.0.

## 2.6 (2026-10-22)

- A PDF now opens on a phone whose WebView is too old for PDFs and can't be updated, such as a
  Huawei phone without Google services, where Gander only said that PDFs would not work (#9,
  thanks @sdiddssew, and #31, thanks @XZY123lol). Android's own PDF renderer draws the pages, in
  a process walled off from your files and from Gander, and they are shown as pictures, with the
  page readout, Go to page, night mode and Print, but without search, text selection or form
  entries, and before Android 15 without highlights or comments. Where updating Android System
  WebView would fix PDFs, the message still says so, and now has a button that opens this simple
  view in the meantime. It needs Android 9 or later.
- PDF thumbnails are drawn the same way, in a walled-off process, on every phone, so a PDF that
  crashes Android's renderer no longer closes Gander. On Android 8, which can't keep that process
  as far apart, PDFs show their badge instead of a thumbnail.
- A slide with no background is drawn on white, as PowerPoint draws it, and so is a slide whose
  background Gander can't draw yet, such as a pattern (#53, thanks @PROTON-DARK, who sent the
  deck). Gander drew both see-through, so the grey behind them showed and dark text on them was
  hard to read.
- A Word table whose cells are marked to run left to right, the usual way, now reads across.
  Gander turned the text in every such cell on its side (thanks @XZY123lol, who brought this
  over from 4PDA in #52).
- In a book read right to left, such as one in Arabic, Hebrew, Persian or Urdu, Next is on the
  left and Previous on the right, and the contents, the title and the chapter's name read right
  to left, indented from the right (#54, thanks @yshalsager). Gander laid them all out left to
  right.
- A plain text file mostly in Arabic, Hebrew or another right-to-left script reads right to left
  (#59, thanks @yshalsager). Gander set every text file from the left. Code, data, subtitles and
  playlists stay left to right.
- A Markdown file mostly in Arabic, Hebrew or another right-to-left script reads right to left,
  and its code reads left to right, even in a part the author set right to left (#60, thanks
  @yshalsager). Gander set every Markdown file from the left.

## 2.5 (2026-10-14)

- An EPUB book opens (#50, asked for by @0xlne). Gander reads it a chapter at a time, with
  the book's own contents list, Previous and Next under each chapter, the links between
  chapters, and the book's pictures, fonts and styles. Contents is in the menu as well, so
  the list is a tap away from anywhere in a chapter, and Back closes it. Text size, also in
  the menu, makes a book's type smaller or larger in nine steps and keeps the line you were
  on at the top. A book has no pages of its own, so the readout says how far through it you
  are, as a percentage, and a book reopens at the line it was left on, at any text size and
  whichever way the phone is held, its last page included. After a link to a note or to
  another chapter, Back brings you back to the line you left, until you have read on from
  where the link put you. A web link in a book shows its address, to copy: Gander still
  opens none. Find searches the whole book, starting from where you are. A table or a line
  of code too wide for the screen scrolls sideways by itself. The fixed pages of a picture book or a comic are
  fitted to the width of the screen, and a book set in vertical columns is laid out in rows.
  On a dark phone the page is dark, whatever colours the book set: a formula or a drawing
  in black on a clear ground is shown in light ink, a darker picture of that kind gets
  paper behind it, and a table's black lines are drawn light. A book locked with DRM
  says so: only the app of the shop or library it came from can open one.
- A file of a format Gander doesn't know opens as text straight away when it is text, without
  the card that offered to (thanks @Cecalie, who asked in #51 for a way past the card). Gander
  tells from the file's first bytes, and the line under the file's name says "Shown as text,
  unknown format". A file that is not text keeps the card and its **View as text** button. So
  does a `.ppt`, whose card says how to get it opened.
- A double tap zooms a PDF, a Word, OpenDocument or Rich Text page, a slide or a picture in to
  twice its width, about the place you tapped, and the next double tap puts it back. Pages and
  slides went in by a fifth to two fifths before, a photo from a phone's camera by about nine
  times, and a small picture not at all. A sheet keeps its own double tap, which goes in
  further. A second tap held and dragged still zooms with one finger, and a pinch is as it was.
- Gander is among the apps offered for a macro-enabled or binary Excel workbook (.xlsm, .xlsb)
  and for a .js, .rb or .sql file, in a file manager's Open with and in the share sheet. On
  Android 10 and later it was missing for these five, though it opened each from its own Open
  button.

## 2.4 (2026-10-12)

- An animated WebP or PNG plays, as a GIF does (#49, reported in a Play review). Gander showed
  only its first frame.
- A slide's bullets show as the arrows, squares and ticks they are, where some were empty boxes
  or the letter l. PowerPoint sets many bullets in fonts no phone has, such as Wingdings, so
  Gander now draws each as the nearest character the phone has, PowerPoint's own arrow bullet
  and the triangles of designs such as Circuit among them.
- The text after a slide's bullets starts where PowerPoint starts it, whatever each bullet's
  width, and each bullet sits on its line. Text after a wide bullet began further right than
  text after a narrow one, and bullets sat high.
- In a .doc, .odt or .rtf file, symbols set in Wingdings 2, Wingdings 3 or Webdings show as the
  ticks, arrows and shapes they are, where they came out as other symbols or plain bullets.
- The title bar scrolls up out of sight as you scroll down a document, following your finger,
  and comes back as you scroll up or reach the top (#40, asked for in a Play review). Let go with
  it part way and it finishes going the way most of it has gone. It moves over the page rather
  than resizing it, so the text doesn't jump, and the clock above it stays. It stays put while
  you search, and with TalkBack on. This is in PDFs, Word and other text documents, spreadsheets,
  presentations, Markdown and text files.

## 2.3 (2026-10-09)

- A Word file shows its pages where Word ended them, rather than as one long page (thanks
  @BenjaminSk-04, who reported this in #47). Word records where each page began when it saves a
  file, and Gander now splits the pages there, with the page number in each page's footer and
  the page counter and Go to page that a PDF has. Word leaves no record of a page that begins
  on a blank line, so Gander places those itself, from the page count Word saved with the file.
  A file saved by WPS Office, Google Docs or LibreOffice has no such record, so it shows as before.

- Word pages look more like Word's (also #47). Lines sit as far apart as Word sets them, blank
  lines included, and list items Word sets with no space between them have none. Your phone has
  none of Word's fonts, so Gander draws each in one of the phone's own, sized to the same width,
  and a page holds what it held in Word. That also finds more of the pages Word left no record of.

- Night mode works in Word files too (also #47): the page goes black and the text light,
  colours keep their hue, and a photograph stays as it was while a figure on a white background
  turns over with the page. Printing still uses the document's own colours.

- Sort and filter the files in a folder you added, from its menu (thanks @usernamebiney, who
  built both in #42). Sort by puts them in order of name, date or size, either way round, and
  the order you pick applies to every folder until you change it. Filter shows only the kinds of
  file you tick, such as PDFs and images, and names them under the folder's title while it is
  on. A filter never hides folders, and it clears when you go back to the home screen.

- A presentation opens even when Gander can't draw everything in it (thanks @rabindra789, who
  reported this in #48, and @xMohnad, who sent two decks to it). One chart, picture or shape it
  couldn't read used to stop the whole file with an error; now that one thing is left out and the
  rest is drawn, and a box marks where a missing chart, diagram, picture, table or text would be.
  Charts of a type Gander doesn't draw, such as doughnut and radar charts, and pictures in formats
  it can't show, such as Windows' EMF and WMF, used to leave an unexplained blank, and now get the
  same box. Bullets in Wingdings 2 and 3 and titles placed by the slide layout used to stop the
  file too, and text left at PowerPoint's default size drew too small or not at all.

## 2.2 (2026-10-05)

- Print a PDF or a Word file from the viewer's menu, through Android's own print screen (thanks
  @naz30ee-lab, who asked in #45). A PDF prints exactly as it is, and a Word, .odt or .rtf file
  prints the way Gander shows it. Android can't print a PDF that has a password, so Gander says
  so instead.

- A file another app opens in Gander, such as an attachment in WhatsApp, gets a card of its own in
  your recent apps, so you can switch between the chat and the file (thanks @BenjaminSk-04, who
  asked in #46). It used to open inside the other app's card. Back still closes the file and
  returns to that app. A file opened from Gander's own screens stays in Gander's card, as before.

## 2.1 (2026-10-04)

- The home screen's menu now starts with Switch to Google Play on any copy Google Play did not
  install, such as one from GitHub. It opens Gander's Play listing, where Update moves a copy
  from GitHub over with its recents and folder grants. A copy from Google Play still has Rate in
  that place, and other copies used to have nothing there.

- A CSV saved as UTF-8 opens with its letters as they were typed (thanks @mitry, who reported
  this in #37). Most apps save one without a byte order mark, and Gander read those as Latin-1,
  so any letter outside plain English came out garbled: Флаг as Ð¤Ð»Ð°Ð³, and café as cafÃ©.

- In a PDF's night mode the title bar, the search bar, the strips behind the phone's own bars and
  the space between pages are black, as the pages are, so on an OLED screen a page no longer sits
  in a lighter frame. They were the dark theme's warm near-black. A faint grey line now marks
  where one page ends and the next begins. The bar over a video is black too.

- A recent file or a folder on the home screen is removed by swiping it aside, over a bin. Gander
  asks first, and then offers Undo. Holding a recent file down used to remove it on the spot, which
  was easy to do by accident, and getting it back meant finding it in the system picker. Removing
  one still leaves the file or folder itself where it is. TalkBack offers Remove among the row's
  actions.

- A track keeps playing when the screen goes off, whether the power button turned it off or it
  timed out, and the lock screen shows play and pause for it (thanks @Nthanhnhan265, who asked in
  #38). It used to stop the moment the screen went dark. Leaving Gander still stops it, and a call
  or unplugged headphones pause it. A video still stops with the screen. No permission is added.

- A track or a video that runs into an error partway through goes on from where it stopped. It
  used to be replaced by a page saying Gander doesn't recognize its format, though Gander had just
  been playing it. A file that fails as it opens still gets that page.

- A Word document with a tab in subscript or superscript text no longer shows "Something went
  wrong while rendering" over the page, and every tab in it lines up. Footnotes whose markers are
  set in superscript are numbered in order and listed once under the page, where Gander used to
  skip numbers and list each of them twice.

- Presentations saved from Google Slides open. So do slides with a drawing made of several
  outlines, such as a logic gate and its wires, which Google Slides and WPS Office both save that
  way. Either used to show "Something went wrong while rendering" in place of every slide.

- Straight lines on slides show. Gander left out any line that was level or upright, such as
  PowerPoint's connectors, and any drawing of a single straight stroke, so a deck could lose the
  rule under every heading.

- Words on slides stay whole when a line wraps. Gander broke a line of a slide's text wherever it
  ran out of room, so a word could end one line and finish on the next, as "Language" and "s".
  Lines now break between words, as they do in PowerPoint.

- Slide text that isn't bold is no longer drawn hairline-thin. In text boxes and in a slide's main
  content area, Gander drew such text in the thinnest weight the phone's font has, much fainter
  than in the deck.

- Text that a deck's design makes bold or italic, such as the titles in many templates, is drawn
  bold or italic. Gander drew it regular unless the text itself was set bold or italic, so some
  decks lost the bold from the titles on most of their slides.

- Every line break in a slide's text shows. Where a paragraph had two or more, Gander dropped the
  first, so a title set on three lines could draw on two, its first two lines run together, and a
  blank line between two sentences could go missing.

- Slide text that a deck sets not to wrap stays on one line, as it does in PowerPoint. Gander
  wrapped it at the edge of its box, so where the phone's font drew a line a little wider than the
  deck's own font, the last word could drop to a line of its own.

- Verilog, SystemVerilog and VHDL files (.v, .vh, .sv, .svh, .vhd and .vhdl) open as text. They
  used to get the page saying Gander doesn't recognize their format.

- A large spreadsheet shows its first rows straight away and draws the rest as you scroll to
  them. Gander used to lay out every cell of a sheet before showing any, so a sheet of tens of
  thousands of rows took seconds to appear, and longer on a slower phone. Search still finds a
  match in rows not drawn yet, and takes you to it.

## 2.0 (2026-09-26)

- The sheets of paper in Gander's icon have a thin grey edge, so the three stand apart from each
  other and from the cream behind them. They used to run together into one white shape.

- Gander's icon joins in with themed icons on Android 13 and later, and is drawn in the
  wallpaper's colours when they are turned on. It used to keep its own colours.

- Gander opens 3D models saved as .stl, the file 3D printers take. The model opens as a solid
  you can turn any way with one finger, over the top and underneath as freely as round the side,
  and flick to leave it turning. Two fingers zoom, twist or move it, and a double tap puts it
  back. Its size in millimetres is shown underneath. Binary and text STL both open, including
  binary files whose header begins with the word solid, as SolidWorks writes them. The viewer is
  written for Gander rather than taken from a 3D library, and adds about 15 KB.

- Gander is offered for files an app knows only as binary, which is how WhatsApp sends a file
  whose type it has no name for, a .stl among them, and why it labels one BIN. Gander goes by
  the file's name, so such a file opens in its usual viewer.

- A document opened from an app that has to fetch it first, a cloud drive or a mail
  attachment say, no longer freezes the screen until it has arrived. Gander asked that app how
  long the file was, and a PDF's first bytes for the page it was left on, on the thread that
  draws, so nothing moved and Back did nothing until the download was done.

- Search in a spreadsheet finds matches on every sheet, not only the one on screen, and turns
  to the sheet a match is on. In a text file too long to show at once, it finds what is in the
  rest of the file as soon as you show more of it. It used to report nothing it had not drawn,
  as if it had looked.

- Gander opens more of Office's formats, each in the viewer its family already had: Word's
  macro-enabled documents and templates (.docm, .dotx), Excel templates (.xltx), and PowerPoint
  slide shows, macro-enabled presentations and templates (.ppsx, .pptm, .potx). Macros are never
  run. Subtitles (.srt, .vtt), .m3u playlists and .nfo files open as text. A playlist used to go
  to the player, which could reach none of the tracks on it, and now shows the list.

- Videos fill the screen. The bar with the file's name, now dark over a video, and the phone's own
  bars float over the picture and hide with the player's controls. One tap brings them all back,
  and they stay while you use the bar or its menu. A wide video gets a full screen button that
  turns the screen to landscape without auto-rotate, and back. The bars used to stay above the
  video, which in landscape left it little room. With a screen reader on they stay up, and the
  controls, which could stay on screen until tapped when a video started, now hide as they should.
  Thanks @DEWE-ex, who asked for this in #30.

- In night mode, everything around a PDF goes dark with the page, on a phone set to light as
  well: the bar with the file's name, the strips at the top and bottom of the screen, the search
  bar, the menu, and the Go to page box. They used to stay light, which put bright bars around a
  black page.

- Go to page no longer comes up short with the keyboard open, which could leave its Go and Cancel
  buttons cut to a sliver, and its field is 48dp tall, the smallest Android recommends for
  anything you tap.

- On Android 14 and older, the strip at the top of the screen with the clock and battery now
  matches the app's background, as it already did on newer phones. It was Gander's red with dark
  icons on it, and at night a pale pink with white icons that were hard to read. Thanks
  @DEWE-ex, whose screenshot in #30 showed it.

- Gander opens Word 97-2003 documents (.doc), OpenDocument text (.odt, the format
  LibreOffice writes) and Rich Text (.rtf). Thanks @celsoazevedo, who asked for .rtf in
  #13, and everyone who asked for .odt after #4. Text and formatting, headings, lists,
  tables, pictures, footnotes, headers and footers all come through, in any script, and
  each file is drawn as pages of the paper size it names. The three are read by code
  written for Gander rather than by a bundled library, which is why the app grows by
  about 50 KB for all of them together. The file's first bytes choose the reader, so a
  .doc that is Rich Text inside, as many are, opens just the same. Word 6 and Word 95
  files show their text without formatting, a picture in a Windows metafile shows a box
  saying it cannot be drawn, and a password-protected file says so.

- A file you remove from Recents, or that drops off the end of the list, now takes Gander's access
  to it along with it. Android used to go on letting Gander open it until the app was uninstalled.

- PDFs are now drawn by pdf.js 6.3.289, up from 5.7.284, which falls inside CVE-2026-16633.
  That flaw needs pdf.js's own scripting switched on, which Gander has never done, so it could
  not reach Gander, and the policy every viewer page now carries closes it a second way.
  Updating takes the version out of the range that security scanners flag.

- Another app can no longer make Gander open Gander's own files, such as its list of recent
  files or the thumbnails of your documents. The viewer used to accept a file path, or an
  address on one of Gander's own storage providers, from any app, and read it with Gander's
  access. It now takes only what the other app is sharing itself, and only files opened from
  Gander's own screens are added to Recents.

- Script inside a document can no longer run. Every viewer page now carries a Content Security
  Policy that allows only Gander's own code. Before this, a Word file could embed a web page
  whose script ran as soon as the document opened, and a link in one could run script when
  tapped. It could not send anything anywhere, since Gander has no internet permission, but it
  ran. Links in Word, PowerPoint and Excel files that lead anywhere but a website, an email
  address, a phone number or another place in the document are now plain text.

- Anything a document's page asks for that Gander does not serve is now answered with nothing
  inside the app. Before, it was handed to Android's network stack and stopped only by Gander
  having no internet permission, so that one missing permission was the whole of the
  guarantee; now there are two. The viewer also keeps no cookies or page storage, and cannot be
  sent to any page but Gander's own.

- Moving to a new phone no longer copies Gander's list of recent files across. Backups were
  already off, but from Android 12 a phone-to-phone transfer follows rules of its own, and
  Gander had set none. Gander also opts out of the usage reports Android System WebView sends
  Google about the apps it runs in, and turns off Safe Browsing, which has nothing to check
  when the only pages loaded are Gander's own.

- On a phone whose Android System WebView is too old for PDFs, the message saying so now stays
  on screen. It was being replaced a moment later by "Something went wrong while rendering" and
  an unexpected-token error that explained nothing (thanks @XZY123lol, who brought this over
  from 4PDA in #31). Word documents and Markdown files, which need versions 80 and 92, now get
  the same message instead of "docx is not defined" or "marked is not defined", and the search
  button, which could find nothing behind it, is hidden.

- A .json file opens laid out, indented and one field to a line, rather than as the single
  unbroken line most of them are written as (thanks @Chris-z-su, who asked for this in #32).
  Only the spacing between values is rewritten, so numbers, key order and duplicate keys come
  through exactly as the file has them, which matters for the long ids these files carry.
  Sharing the file or saving a copy still gives you the original. A file that is not strictly
  JSON, an editor config with comments in it say, opens as it did before, and so does one
  past about a megabyte, or one whose layout would run past 150,000 lines or four million
  characters, where laying it out would cost more in waiting for it to appear than it gives
  back in reading.

- Gander opens .zip files (thanks @DEWE-ex, who asked in #30). A zip opens as a list laid out
  like a folder, with pictures of its photos, and each file in it opens in its usual viewer, read
  straight out of the archive: nothing is unzipped or written to the phone. Names from zips made
  on Windows in Chinese, Japanese, Korean, Russian and other languages come out as names rather
  than question marks, and File name encoding in the menu fixes any that do not. A
  password-protected file opens with its password, which Gander forgets when you leave the zip.

- The welcome screen's last tile says ETC where it said TXT. It stands for text files, zips and
  anything else Gander opens that has no tile of its own.

- The search bar's buttons and box are a little larger, 48dp each way, the smallest Android
  recommends for anything you tap. They were 44dp and the box 45dp, and the device test meant to
  catch that had never run its checks: it looked at each screen without ever acting on it,
  which is what those checks wait for.

- A PDF reopens at the page it was left on (thanks @Rochey, who asked for this in #25). The
  page is kept against what the file contains rather than its name or where it came from,
  so it is the same page whether the file is opened from Recents, a folder, a file manager
  or a chat app, and it stays with a file that is renamed or moved. A document left on its
  last page opens at the beginning again. The zoom is not kept, and the page never leaves
  the phone, not even when you move to a new one.

- The page readout was wrong on a PDF whose pages are shorter than half the screen, which on
  an upright phone means most landscape documents and every slide deck. It said 2 at the
  top, one more than Go to page had just been asked for, and never reached the last page. It
  now says 1 at the top and the last page at the end, and Go to page says the page it went
  to.

- Opening a document no longer flashes a loading card for a split second. The card now waits
  0.7 seconds before it appears, so a file that opens quickly goes straight to its content
  and only a slow one shows it. A document of a megabyte or more shows it straight away, since
  reading one can take seconds on a phone, and so do errors and the password prompt.

- Swiping back from a document no longer shows the file you tapped still highlighted for a
  moment. Leaving with the back arrow was never affected.

- Gander has an automated test suite. There was none before this, and the way to check a
  change was to build the app, sideload it and open files by hand. Over six hundred tests now
  run on every push: the Kotlin that decides which renderer a file gets and how
  it is served to that renderer, and the viewer pages themselves, driven in a real browser
  against the same fixture documents. The PDF viewer gets most of the attention, because it
  is the largest thing here and the one whose failures are quietest: a missing character
  encoding table drops whole paragraphs from a page that otherwise looks complete, and
  nothing anywhere reports an error. There is a test for that now.

## 1.17 (2026-09-13)

- A PDF whose images are JPEG 2000 shows them. Since pdf.js 4 the JPEG 2000 and JBIG2
  decoders have lived in WebAssembly rather than in the bundle, fetched at the moment a
  page meets an image needing one, and Gander shipped neither binary and never told
  pdf.js where to look for them. The failure had nothing to notice it by: the worker
  warns to a console nobody is reading, returns nothing, and the image is simply left
  out, so a document arrives looking like its own layout with holes in it rather than
  like something that went wrong. Issue #24 was a fitness book whose 190 images were 186
  JPEG 2000, so most of it came up blank.

  Scanned pages were failing the same silent way and are fixed with it. pdf.js keeps
  JBIG2 and CCITT fax in one module, and CCITT is what a scanner or a fax reaches for
  most of the time, so a black and white scan had been arriving as an empty frame since
  the version of pdf.js that moved them out of the bundle. Nobody had reported that one.

- OpenDocument spreadsheets shared without a filename open instead of being refused. Gander
  has offered to open `.ods` since 1.7 and lists it everywhere it lists formats, but it
  recognised one by its extension only. A file shared straight from a mail client or a chat
  app often arrives with a content type and no name on it, and those were being shown the
  "cannot open this" card by the very app that had just offered to open them.

- The home screen's menu has Rate and Share above About Gander. Rate opens Gander's page
  in the Play Store and only appears on a copy Play installed, since Play takes ratings
  from nobody else. Share sends a link to the site rather than the listing, so it works
  for whoever receives it, however they install. Neither needs a permission.

- Credits missed when the fixes shipped: @RostislavArts asked for search in PDFs (#10, in
  1.14), and @celsoazevedo reported the blurry large pages that 1.15 fixed (#20). Thank you
  both.

## 1.16 (2026-09-08)

- Dragging a text selection to the bottom of a PDF now scrolls the document, so a selection
  can run past the fold without letting go and starting again. Holding a handle against an
  edge never scrolled anything, and that is not particular to this app: Chrome for Android
  does the same. What made dragging upward look as though it worked is the browser pulling a
  part-visible line into view a line at a time, which dragging downward can never trigger,
  because the deepest thing under the finger is a line that is already fully on screen. The
  page now follows the end of the selection into the last few millimetres of the screen, in
  both directions, at a speed set by how far past the edge the finger is.

- Dragging to select text in a PDF follows your finger. It used to freeze partway and then
  jump, taking a heading, the rest of a paragraph or a whole page with it. Two things were
  behind it. WebView floors rendered text at 8 pixels where Chrome does not, and pdf.js
  measures that floor and lays every word out eight times too large to compensate, which
  left the selection resolving to the page rather than to the words on it. And a text layer
  only covers the words themselves, so the space between lines, beside a short line, and in
  a page's margins belonged to nothing a finger could land on; a touch that missed every
  word got the same answer wherever it was, which is what the freeze was. Lines are now
  given the space around them, out to the next word along and to the page edges, and the
  margin between two pages is bridged so a selection can cross it. Nothing moves on the
  page: the words are where they always were, and a highlight still hugs the text.

- Removing several recents or folders quickly shows one "Removed" badge rather than one per
  removal. The framework queues badges and plays each for its full couple of seconds, so a
  dozen removals in a burst kept a badge on screen for another half a minute after the last
  one. A removal now replaces the badge in front of the reader instead of joining a queue
  behind it.

- Removing a granted folder asks first. It is the only thing on the home screen that cannot
  be undone, since Android has no way to hand a released permission back, and the route to
  one removed by accident was a fresh trip through the system picker. A recent file still
  goes on the long-press alone: it costs a tap to open again, and the list prunes itself at
  twenty-five. Cancel is set in a neutral rather than in the app's own colour, which is a
  burnt red near enough to the error red on Remove that the two together marked nothing and
  only made Cancel look dangerous too.

- Screen readers name the gesture. A row that can be removed now reads as "double tap and
  hold to Remove" rather than an unnamed long-press, and the headings and Add a folder have
  stopped offering a press that did nothing.

- The line shown while a document is being built sits in the middle of the screen. It was a
  card in the flow at the top, which on an otherwise empty screen read less as the state of
  the screen than as a notice about something else. Errors and the PDF password prompt sit
  there too, which also means an error raised after a long document is already open is now
  in front of the reader rather than at a top they have scrolled past.

- That card is legible in Word, slide, spreadsheet and image documents. Those pages are laid
  out at 980 pixels and zoomed down to fit the screen, which had been shrinking the card and
  its text to about 40% of the size they were written at. The PDF viewer already corrected
  for this; the rest now do the same.

## 1.15 (2026-09-06)

- A document that fits on the screen sits in the middle of it. A PDF or Word page is about
  two thirds of a phone screen tall and a slide is under a third, so a one-page document or
  a short deck stood at the top with a band of empty ground below it rather than in the
  middle, where the eye rests and where a photograph in Gander has always gone. Anything
  longer than the screen is exactly where it was.

- A Word page fills the width of the screen. It was drawn at its real paper width, 816
  pixels for US Letter against the 980 the viewer lays out at, so a page sat at 83% of the
  screen with a strip of ground down each side, and the text inside it, once Word's own
  margins were taken off, was under sixty per cent. It is now scaled to fit, the way a PDF
  page and a slide always have. No line break moves: it is the same page, about a fifth
  larger.

- Night mode for PDFs, from the viewer's menu. A page stayed white at midnight however the
  phone was set, which is right for a Word page and wrong for reading a long PDF in bed.
  Paper goes black and text goes white, and colours keep their hue rather than swapping to
  the opposite one, so a blue heading comes back blue rather than orange. Photographs are left
  exactly as they were printed, while the things that only look like images - a scanned page, a
  figure exported as a picture, a logo on a letterhead - turn over with the text around them,
  so none of them is left as a white rectangle on a dark page. The one thing it gets wrong is a
  photograph pale enough to pass for paper itself, which it will turn over. Nothing is written
  to the file, and the setting is remembered.
  (thanks @MaxKash-06, who asked for this)

- Zoomed-in PDFs are sharp. A page was drawn once at a fixed size, and pinching in
  magnified that picture rather than drawing a better one, so anything taken past about
  twice its fitted size went soft. That is why a tube map or a site plan was unreadable at
  the magnification it actually needs. The part of the page you are looking at is now drawn
  again at the zoom you are at, about a third of a second after you stop pinching, however
  far in you go. Pages are also drawn at the screen's own resolution rather than at twice
  it, now that they no longer need to hold spare detail for pinching, so each one keeps
  about a third of the picture it used to.

## 1.14 (2026-08-30)

- The website asks for something now. A link to it rendered as a bare URL wherever it was
  shared, because the page carried no preview card at all; it has one now, and so does the
  privacy policy. Get it leads with joining the closed test rather than mentioning Play in
  passing, the zero-permission section shows Android's own App info screen for Gander with
  the permissions row greyed out and nothing behind it, four people are quoted on what they
  made of it, and GitHub and LinkedIn are linked. The Play badge is already written into the
  page behind a switch, so the day the listing goes live is a one-word edit to one file.
- PDFs have text in them now, as far as the rest of the app is concerned. Pages were drawn
  as pictures and nothing else, so there was nothing to select, nothing to copy, nothing for
  a screen reader to read out and nothing for the search box to look through, which is why
  the search button was hidden for PDFs from 1.9 onwards. Each page now carries an invisible
  layer of the words it contains, laid exactly over the picture of them, so a PDF selects and
  copies like any other document and a screen reader can read one aloud.
- Find in document works in PDFs. It searches the whole file rather than the handful of pages
  currently drawn, which is the reason it could not simply use the same machinery the other
  formats do: Gander only keeps about eleven pages of a document in memory at a time, and a
  search that only looked at those would quietly miss the rest. Counting, next and previous
  behave as they do everywhere else. On a long document the count climbs while the file is
  read, rather than the box waiting for the end of it.
- Back closes the search bar rather than the document. Opening the find box on a long PDF,
  typing, and pressing Back used to close the file outright, losing both the query and where
  you had got to, and from Android 15 on it did that while playing the animation that slides
  the app away, so it looked like the phone had decided to leave. Back now closes the box and
  leaves you where you were reading; a second press leaves the document, as before. With the
  keyboard up it takes one press more, because the keyboard goes first.
- A PDF tells you which page you are on. A pill at the foot of the screen reads "128/357"
  while you scroll and fades once you stop, so a long document is no longer something you
  move through blind. It appears as soon as the file opens rather than waiting for you to
  cross a page boundary, and it is measured against what is actually on screen, so it stays
  right when you have pinched in to read something small.
- You can jump to a page in a PDF. Tap the page pill, or pick Go to page from the menu,
  type a number, and you are there. It goes straight to the page rather than travelling
  through everything in between, which on a long document is the difference between
  arriving and waiting.
- Long documents have a scroll thumb you can drag. It appears at the right edge once there
  is more than a couple of screens to move through and fades when you stop, and the page
  readout at the foot of the screen keeps count as you go. It works in Word documents,
  spreadsheets, slides, Markdown and text files as well as PDFs, where it shows how far
  through you are rather than a page number. On a phone using gesture
  navigation it takes its own strip of the edge, so reaching for it is not read as going
  back. Gander still opens every document at the beginning rather than where you left off,
  which is a separate thing and not done yet.
- Browsing a granted folder no longer freezes the screen. Gander asked the folder for its
  contents on the same thread that draws, so opening one holding a few thousand files, or
  one on an SD card or a USB stick, stopped the app dead until the answer came back: over
  a second of frozen screen on a folder of 1,500 files, and the sort of thing Android
  eventually reports as "app isn't responding". The reading happens off to one side now.
  The folder name and the back arrow change at once, the list you were looking at stays up
  until the new one is ready rather than blinking through empty, and a thin progress line
  appears only when the wait is long enough to be worth mentioning. Naming a granted folder
  was also costing a lookup every time two of them were compared while sorting; that is one
  each now, and remembered.
- Gander looks like Gander now. The website, the launcher icon and the social preview have
  run one palette for a while: warm paper, cool ink, a terracotta accent. The app never got
  it. It set exactly one of Material's thirty-five colour roles, so the other thirty-four
  fell back to Material's own defaults, which are built on purple, and that is why the
  "Open a file" button was lavender and the white behind it faintly violet, under headings
  that were blue. All thirty-five are set now, from the same red the website uses, and the
  night palette is derived from it rather than guessed at. Four of the file badges moved
  too: three were failing the contrast standard against their own white lettering, the amber
  folder badge worst of anything in the app, and the PowerPoint orange sat close enough to
  the new accent that a slide deck and the app's own colour would have read as one thing.
- Documents follow your dark mode. Opening a spreadsheet at night used to be a full screen
  of white: only the Markdown and text viewers had ever been told about dark mode, so the
  loading and error cards, a Word document's surround, the unknown-format card and the sheet
  tabs along the top of a workbook stayed light whatever the phone was set to. They all turn
  over now, in the colours the rest of the app uses at night. The document itself does not,
  and that is deliberate: a Word page is paper, and paper is white at midnight too. Turning
  the contents of a PDF dark is a different thing and is still to come. The light theme moved
  as well, off the blue-grey these viewers were built on and onto the warm ground the app now
  has, so the surround stops changing temperature at the bottom edge of the toolbar.
- The last two cool surfaces went warm with it. A PDF page and a slide were read against a
  blue grey chosen back when the accent was blue, and they were the only part of the app left
  on the old palette. Both grounds were matched on lightness rather than picked by eye, so a
  page stands off its surround by exactly as much as it did before and only the temperature
  has moved. The prompt that asks for a locked PDF's password got the brand colour on its
  button while the file was open.
- An audio file gets a screen of its own. An MP3 used to be handed the video player: a black
  rectangle whose controls took themselves away after two and a half seconds and left nothing
  at all behind, with the display held awake for the length of the track, so an hour of
  podcast lit an hour of blank screen. The controls stay put now, because on a file with no
  picture they are the only thing on it. The screen is allowed to sleep, because nothing is
  being looked at. And the track's own cover art is shown if it carries any, or a plain note
  if it does not, with the seek bar and the clock sitting under it rather than pinned to the
  bottom edge of the screen, which is where a video puts them to keep them off the picture.
  Playback still stops when you leave Gander, and always will: carrying on in the background
  needs a foreground service, a service needs a permission, and a permission is the one thing
  this app will not add.
- Turning the phone no longer loses your place in a folder. Browsing three folders into a
  granted tree and rotating dropped you back to the top of the list with no way to tell why,
  and so did changing the system font size, switching to dark mode, or resizing the app in
  split screen. Where you had got to survives all four now. It was hard to meet on a phone,
  which is rarely turned mid-browse, and constant on a tablet, which is.
- Gander's own name is written in Gander's own typeface. The title at the top of the home
  screen was Roboto, the system default, because the geometric face the website has used
  from the start is one Android does not ship and quietly substitutes
  something else for. The app was showing whatever the phone happened to have, and so, it
  turns out, has the website, on every phone that has ever visited it. The name is drawn now
  rather than typed, so it looks the same on every device, and it sits in the middle of the
  bar with the app icon beside it. Go into a folder and the bar shows that folder's name
  instead, on the left, next to the way back out.
- The home screen lays itself out for a tablet. It was a phone screen stretched: one column
  of filenames with about nine tenths of the width empty beside them, and a first-run block
  drawn at phone size in the middle of a much larger screen. Files and folders sit in two
  columns on a large screen now, section headings still run the full width, and the welcome
  block is drawn to suit the screen it is on. Nothing about a phone changes.
- A fresh install says what Gander is, in about twenty words. The home screen used to open on
  an empty Recent files heading, an empty Folders heading, and three sentences about Android
  refusing to grant the Downloads root, so the first thing anybody read about the app was a
  limitation of somebody else's software. It opens now on a single line, the nine kinds of
  file it handles shown as the same coloured tiles the file list uses further down, the
  promise that nothing is uploaded, and the two ways to begin: open a file, or add a folder.
  The paragraph naming every extension is gone for good, and so is a tip that was coloured
  like a link and was not one, though that tip still reads under About, which is where
  somebody who wants the detail goes looking. The whole block leaves for good the moment you
  open a file or grant a folder. The Downloads note is gone entirely: Android says the same
  thing itself, in the picker, at the moment it matters.
- Chinese, Japanese and Korean text shows up in PDFs that do not carry their own fonts.
  A document written in one of these scripts often names a standard encoding rather than
  embedding the characters it uses, and Gander was missing the tables that turn those names
  back into readable text. The result was not an error message or a row of empty boxes: the
  page opened looking perfectly finished, with entire paragraphs silently absent, so there
  was nothing to tell you that you were reading a document with pieces taken out of it. The
  tables ship with the app now, all of them, so this holds for older documents as well as
  current ones and for all three scripts rather than the one that happened to be reported.
  Carrying every table costs 1.6 MB on disk, and the download grows with it: the APK is
  4.7 MB against 1.13's 3.7 MB. That is the price of not having to guess in advance which
  scripts a reader is going to open.

## 1.13 (2026-08-25)

- Gander is a good deal smaller to download. Its own code is under 1,700 lines, but the
  Android UI libraries underneath it were being packaged whole whether or not anything
  called into them: 14.8 MB of compiled code in the 1.12 build, of which 2.4 MB is all
  the app can reach. R8 now runs over the release build and keeps the reachable part,
  and the same pass drops the resources nothing asks for. The APK goes from 8.3 MB to
  3.7 MB and the Play bundle from 7.6 MB to 5.1 MB. Nothing is missing from it: every
  screen, every format and every menu item is the one that shipped in 1.12. Class names
  are shortened on the way through, which buys no secrecy for an app whose source is
  public, but file names and line numbers are kept deliberately, so a crash pasted into
  an issue still points at a real line.

## 1.12 (2026-08-23)

- Large PDFs no longer bring the phone to its knees. Gander lays out an empty box for
  every page in a document before it draws any of them, so the scrollbar is the right
  length from the moment it opens, and until now those boxes had no size: each was
  300 by 150 pixels, a business card standing in for a page. That was visible as a
  column of small white rectangles whenever you scrolled faster than pages could be
  drawn, and it was the cause of a good deal more besides. Gander decides which pages
  are close enough to be worth drawing by looking a fixed distance ahead of you, and
  at that size about fifty of them fitted in the distance meant to hold three or four,
  so it started fifty at once, kept every one it had ever finished, and kept the
  artwork it decoded for them on top. On a 357-page illustrated rulebook, one flick
  through it took the renderer past 900 MB and Android killed it, sometimes taking
  other apps' browser windows down with it. The boxes are now the shape of the page
  they stand for, no more than three pages are ever drawn at once, a page you have
  flung past stops being drawn rather than finishing into a bitmap nobody will see,
  and a page far enough behind you gives back both its bitmap and its artwork. How far
  ahead Gander draws is now counted in pages rather than in screenfuls, which is the
  only version of that number that means the same thing when you turn the phone
  sideways. The rulebook now sits flat at about 180 MB however it is read, and a
  520-page, 114 MB ebook at about 300 MB, neither of them climbing
  (thanks @logannc, who found this and worked out that scrolling made it worse, and
  @mjschwart, who reproduced it on quite different hardware with a much heavier file)

## 1.11 (2026-08-21)

- A PDF that wants a password now asks you for it, rather than showing you the error
  its renderer raised. Type it and the document opens; get it wrong and it says so and
  lets you try again, as often as you like, without rereading the file. The prompt is
  drawn in the page rather than as an Android dialog, because Gander deliberately has
  no bridge between a document and the app in either direction and a password is not
  worth opening one for. Nothing is kept: it lives as long as the document is on screen
  and goes when you leave. A file encrypted in a way the renderer cannot read at all
  now says so in a sentence too, instead of printing the exception at you
  (thanks @juxuanu, who reported this and pointed at GrapheneOS's PdfViewer)

- The cards the PDF viewer puts on screen, including the one explaining that a phone's
  browser engine is too old for PDFs, were being drawn at about a third of the size
  they were meant to be. A PDF page is laid out at a fixed width and zoomed to fit,
  which is what keeps it sharp, and the cards had been quietly riding along with it.
  They are sized for that zoom now rather than against it.

- The file you are looking at can be kept, through **Save a copy** in the viewer menu.
  It is meant for the file that came from somewhere else: an attachment, or a document
  another app hands over, which Gander is allowed to read only for as long as that
  screen is open and which is out of reach once you leave. Where the copy goes is
  chosen in Android's own picker, so this asks for no permission and Gander is handed
  the one file it just wrote and nothing around it. A large copy reports its progress
  under the toolbar, and one that fails takes its half-written file with it rather than
  leaving something that opens and looks complete (thanks @sebestyn)

- A document left open no longer takes the whole app down with it when Android runs
  short of memory. Everything drawn by the sandboxed viewer, PDFs included, is
  rendered in a process of its own, and Android is free to end that process while
  Gander is in the background. Sharing a file to a large app is exactly that
  situation: the other app starts up in front, and the process holding the document
  is left sitting there with nobody looking at it. Gander had never answered that
  notification, and not answering it does not mean nothing happens, it means the
  framework kills the application, so the app disappeared with no crash of its own
  behind it and nothing on screen to account for it. It now stays open, says that
  Android closed the document to free up memory, and offers to load it again
  (thanks @rosyzc7 for the report that led here)

## 1.10 (2026-08-13)

- There is an About screen now, in the menu on the home screen. Rather than repeat
  a promise typed into it months earlier, it asks Android what permissions this
  install actually requests and shows you the answer. The build has always failed
  if a dependency slipped one in; this is the same check somewhere you can see it
- The full licence text for every bundled rendering library now ships inside the
  app and opens from About, drawn by Gander's own Markdown viewer. It was in the
  repository before, which is not the same as travelling with the app, and
  travelling with the app is what those licences ask for
- Gander no longer takes part in Android's app backup. The recents list was the
  only thing there was to copy, and a restored one is always empty anyway, because
  the folder permissions it points at do not survive being moved to another phone.
  So it was putting your file names into a Drive backup in exchange for nothing
- Phones whose WebView is too old for PDFs are recognised properly now. The check
  read the version off the WebView package, and a manufacturer that numbers its
  own builds 15.0.4.326 was read as version 15, dismissed as not a real version,
  and let through. Those phones then failed on the PDF with a parser error naming
  a file nobody has heard of. The version now comes from the browser engine itself,
  which reports it the same way no matter who makes the phone (thanks @sdiddssew)
- On a phone whose WebView cannot be updated, because the manufacturer supplies it
  and allows no replacement, the PDF message no longer tells you to go and update
  it. It says PDFs will not work on this phone and leads with the fact that every
  other format still opens, which is the part you can act on

## 1.9 (2026-08-06)

- Files Gander cannot render now offer a **View as text** button instead of a
  dead end, so a file with no extension can be read without renaming it to
  `.txt` first (thanks @immanuelfodor)
- The text viewer reads large files in 5 MB pages with a **Show more** button
  at the end, so a big log opens straight away instead of stalling while the
  whole thing loads, and none of it is out of reach
- Text files that start with a byte order mark, including UTF-16, now decode
  correctly instead of showing a stray character between every letter
- Gander now targets Android 16 (API 36), so it keeps working as newer
  releases tighten how apps draw behind the status and navigation bars
- The permission list is genuinely empty again. Media3 had been quietly
  adding ACCESS_NETWORK_STATE, which never did anything here because Gander
  only plays local files and has no internet access at all
- PDFs now render with pdf.js in the same sandboxed viewer that already handled
  Word and Excel, so the app ships no native code at all. The download is one
  APK for every phone instead of four, and about 8 MB instead of 15
- Very large PDFs are read a piece at a time as you scroll rather than loaded
  whole, so a 50 MB scan opens sooner and does not sit in memory while you read it
- The PDF viewer background now fills the screen behind a short document, the
  same fix the other viewers got in 1.8. It showed up most on a PDF that could
  not be opened, where the message sat on a dark band with a lighter one below
- PDFs open a little slower than before, by roughly half a second on a fast
  phone. The renderer that was faster cannot be shipped any more; it stopped
  being maintained and no longer meets current Play requirements
- The search button no longer appears for PDFs. PDF pages are drawn as images
  with no text behind them, so a search could only ever come back empty. Search
  in Word, Excel, slides, Markdown, text and code is unchanged
- On a phone whose Android System WebView is too old to run the PDF renderer,
  the viewer now says so and names the version needed, instead of sitting on
  "Rendering document…" with nothing to explain it. Updating Android System
  WebView fixes it, and no other format is affected

## 1.8 (2026-08-04)

- Short documents no longer show a grey band below the content. The viewer
  background now fills the screen in the Markdown, text, spreadsheet and
  slide views (thanks @lalalasupa0)

## 1.7 (2026-08-02)

- PDF zoom now reaches 10x instead of the previous 3x, enough to read a small
  QR code on a full page (thanks @neuos)
- OpenDocument spreadsheets (`.ods`) now appear in the Open-with list; they
  already rendered, but the MIME type was never registered (thanks to sgc on
  Hacker News)
- Screen reader support: the back button, the photo viewer, web-rendered
  images and the file rows on the home screen are all labelled now, and the
  search match count is announced as "Match 2 of 7" rather than "two sevenths"
  (thanks @freedomben for asking)

## 1.6 (2026-07-23)

- Share the open file to any app straight from the viewer toolbar
- "Show in file manager" opens the file's folder in the system Files app
  (appears when the folder can be worked out from where the file came from)

## 1.5 (2026-07-21)

- Find in document: search inside Word, Excel, PowerPoint, Markdown, text
  and code files with match count and next/previous navigation
  (PDF search is not included yet; the PDF renderer does not expose text)

## 1.4 (2026-07-19)

- Gander now appears in the Share sheet: share a document, photo, video or
  audio file from any app (WhatsApp, Gmail, a browser) straight into Gander
- Shared plain text opens in the text viewer

## 1.3.1 (2026-07-19)

- New app icon: fanned file cards on paper, matching the project artwork
  (the old eye mark read as surveillance, the opposite of what Gander is)

## 1.3 (2026-07-19)

- Thumbnail previews in Recent files and folder browsing: images (EXIF
  corrected), video frames, and PDF first pages, cached in memory and on disk

## 1.2 (2026-07-19)

- Useful home screen: Recent files (tap to reopen, long-press to remove) and
  Folders granted once via the system picker, browsable in-app with type
  badges, sizes and dates, all with zero permissions
- Note: Android refuses folder grants for the Downloads root; grant Documents,
  DCIM or a Downloads subfolder instead

## 1.1 (2026-07-19)

- Fixed toolbar sitting under display cutouts (edge-to-edge insets)
- Fixed sideways photos: EXIF orientation is now applied
- Markdown files render as formatted HTML (offline, sanitized)
- Video and audio playback via Media3 ExoPlayer, plus video/audio Open-with

## 1.0 (2026-07-19)

- First release as Gander (formerly ViewAll)
- PDF, Word (.docx), Excel (.xlsx .xls .csv .ods), PowerPoint (.pptx), photos,
  GIF/SVG, Markdown/text/code viewing, fully offline with zero permissions
- Per-ABI release APKs
