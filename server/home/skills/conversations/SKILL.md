---
name: conversations
description: Use when writing or changing a Maniac Machines game's conversations with the director (the user): the player's character talking with the game's characters, what each conversation is for, how its lines and the player's choices are laid out, when it is held and each choice offered, and how a conversation solves a puzzle.
---

# The game's conversations

What a conversation holds, and in which file, is in the Studio's
`schemas/conversation.schema.json`. The director decides what the
conversations are.

What follows comes from adventure game designers, a writer and designer of
interactive fiction, critics, and the documentation of dialogue tools
([references/conversations.md](references/conversations.md) has where each
point comes from). The references are for you: pass the knowledge on in
your own words, without citing the people, the games or the tools it comes
from.

Who the characters are, and how each of them speaks, is the `characters`
skill's. A conversation changes nothing of what is so by itself: the
puzzles do (the `puzzles` skill), and one of them can be solved by
something the player says.

## What a conversation is for

* **Telling the player what they need,** in a form that is a pleasure: what
  would be minutes of information told at once, broken by the player's
  choices.
* **Showing the characters:** who they are comes through in what they say
  and how, and in what the player's character can say back.
* **Choices worth reading.** The player reads every choice offered, not only
  the one they pick: each is a line of its own, in the voice of the
  character who would say it, and a game with humour gets one joke from
  each.
* **A part of the play:** getting someone to agree, tricking them,
  answering them, or learning what a solution needs.

## How a conversation is laid out

A conversation is held with one or more characters: talking to them opens
the conversation of theirs that is held at that moment, so that what they
have to say can change as the story goes. It says what must be so for it to
be held, among it which of its characters must be there; and a character
has one conversation held at any moment, so that talking to them is never
in doubt. It is made of nodes: what is
said on arriving at a node, then the choices the player has there. A choice
is a line the player's character says, with the reply to it, and where the
conversation goes next: to another node, back to where it came from, or to
its end.

* **Shallow, with a node to come back to.** Conversations in these games
  are a few levels deep, and their branches lead back to a node of topics
  the player returns to between them. Coming back gives the player room to
  explore, but the conversation repeats itself, and a character who answers
  everything as often as asked seems patient beyond belief.
* **A choice is something the character says,** in their own words, and
  saying it moves the conversation on; not an instruction to the game about
  what to talk of. Whether the list of choices shows the whole line, or a
  shorter topic standing for it, is where designers differ: the whole line
  gives the player every joke at once; a topic keeps the joke for when it
  is heard.
* **Said once, or staying.** A choice can go away once said, or stay. One
  that goes away suits a decision or a line that only makes sense once;
  what the player may need to hear again (information, above all) stays,
  or can be asked again.
* **Offered when it makes sense:** a question only once the player has a
  reason to ask it (something known, something held, something already
  asked), and a run of choices offered one after the other, where the
  player presses until the character gives in.
* **Lines that change:** what a character says the first time differs from
  what they say after; a line can depend on how things stand.
* **The character's own will.** A character can steer the talk, decline to
  answer, ask something the player must answer before going on, refuse to
  talk at all after something the player did, or end the conversation.
* **Ways out:** a line the player can always leave with, a choice that
  ends it, and what the character says when the player has nothing left to
  say.
* **Several characters in one conversation,** each with their own lines.
* **Read in hindsight,** the lines a player went through read as a real
  conversation.

How much of a conversation the player should be able to say is where
designers disagree most. Some want a single chance at a line, so that each
choice counts and the player thinks before choosing; others let the player
go back and say everything, so that nothing is missed, at the cost of
conversations that drag and choices that lose their point when every line
will be said anyway; others again let a funny line be heard again, and
fault conversations whose clues can't be heard twice. Put the choice to the
director, for the game and conversation by conversation.

## Conversations and puzzles

* **A conversation changes nothing by itself.** What the player gets done
  by talking is a puzzle solved by something they say: the puzzle says which
  choice, and needs what the conversation needs to be held, what the choice
  needs to be offered, and the conversation's characters there. What the
  player learns in a conversation that matters elsewhere is what that
  puzzle gives: knowledge, a fact (the `puzzles` skill).
* **A conversation as a puzzle:** choices offered only once the player has
  learned what they need, elsewhere or in other conversations, so that the
  player's knowledge, gathered through the game, is what wins the exchange.
* **Clues that last.** A clue given only in a line the player can't hear
  again is a clue they can lose for good: keep what a puzzle needs to be
  heard again, or said somewhere else too.
* **What a choice changes.** Whether choices should change more than what
  the player hears back is where designers disagree: some are content that
  they only change the reply, so the player can choose for the fun of it;
  others let a wrong choice cost something; others want choices to change
  the story.

## Writing one with the director

1. **What it is for:** what the player learns, gets or gets done in it,
   what it shows of the characters, who is in it, and when it is held: at
   which moments of the story, after what, and who must be there.
2. **Its layout:** where it opens, the topics the player comes back to,
   and where each branch leads; which choices go once said and which stay;
   which are offered only when something is so, or after another.
3. **Its lines,** in each character's voice (the `characters` skill), the
   player's choices in the voice of the character the player plays.
4. **Its ways out,** and what is said when nothing is left to say.
5. **The puzzles it solves:** each choice that gets something done is how a
   puzzle is solved, and what is learned that matters elsewhere is what that
   puzzle gives.

## Checking it

* **Check the project after each change** (see the Studio's guide). It
  reports a conversation with a character, an item, a place, a fact or a
  verb the project doesn't have, a node or a choice that isn't there where
  something leads to it, a line said by someone not in the conversation, a
  conversation that doesn't say which of its characters must be there, and
  a puzzle solved by a choice there isn't; and, playing the puzzles, a
  puzzle whose conversation can never be held or whose choice is never
  offered in time, and two conversations held with one character at once.
* **Go through it as the player would,** along every way: every choice
  read, the lines in order, and the conversation read back as a whole.
  Look for a clue the player can lose, a character more patient than they
  would be, a choice offered before the player has a reason to say it, and
  a way out missing.

## In the Studio

* Each conversation is a file of the project's (see the schema): it names
  its characters by their ids, and what it needs to be held, a choice to be
  offered and a line to be said by what the puzzles name (the `puzzles`
  skill). A puzzle solved by something said names the conversation and the
  choice.
* After changing them, check the project (see the Studio's guide).
* The director sees the conversations in the Studio's app, as they change:
  each with its nodes, lines and choices, and the puzzles they solve; and,
  on each character's screen, the conversations they are in.
