King, I think StoryLua has the potential to be something much more interesting than just another AI comic generator.

The central idea I'd build around is this:

**StoryLua helps people turn stories in their heads into actual comic books, even when they don't know how to write stories, develop characters, draw, or create comic panels.**

Think about someone who has an idea like:

"I want to create a comic about a boy who discovers that his shadow is alive and has been protecting him from something."

That's all they have. No plot, no character descriptions, no dialogue, no understanding of storytelling, and absolutely no artistic skills.

StoryLua should be able to take that little idea and guide them all the way to a polished comic.

The important distinction is that **StoryLua shouldn't just generate what the user asks for. It should help the user figure out what they want to create.**

Let's design the experience from the user's perspective first, then connect every stage to the technical implementation.

# **1. The overall StoryLua experience**

# **From imagination to comic book**

[Editions Dupuis, éditeur de BD et beaux livres - Toute l'info et l'actu sur nos BD](https://images.openai.com/static-rsc-4/gMb024_sqjEkeH_dH5HJpYbmnW0D096131eKxX5rmh7Z5uvvmfbRbsMzEgMxRYbjLP46ZoMlhPRfsqreEy0Q3KUkOgML_EAajFbscI2__fQzgRqzCrtrssKDEOPqITJafSTpQn0-0JHMBErCndsmU-Gy6LJEnswItp_IyPoVaN4?purpose=inline)

[dupuis.com](https://www.dupuis.com/?utm_source=chatgpt.com)

1. **Discover**

   The user tells StoryLua what they have in mind.
2. **Develop**

   StoryLua helps turn the idea into a story concept.
3. **Build the characters**

   StoryLua develops characters, personalities, appearances and relationships.
4. **Structure the story**

   StoryLua creates the plot, chapters, scenes and dialogue.
5. **Create the visual world**

   Characters, environments, art direction and visual references are established.
6. **Generate the comic**

   StoryLua converts scenes into panels, with illustrations and speech bubbles.
7. **Edit and publish**

   The user reviews, makes changes, exports and shares their comic.

One important product decision: the user should never feel forced to understand all these stages.

StoryLua handles the complexity behind the scenes and only introduces decisions when the user needs to make them.

# **2. What happens when someone opens StoryLua?**

Let's walk through an actual user journey.

## **The home screen**

[Morfeu AI to Launch GenAI Video Engine 'Laila' AI-Powered Storytelling App at Web Summit 2024](https://images.openai.com/static-rsc-4/tFRe4MZ68JpFYBiOH9ar9vUgAYZHJMK5ckBplTZboRBdh5WH4-Txy7RO3ZKCxLkZOl5RzfHNL30EsqzasfFtndTsvXRGcvohI2_Kdw1jERmbp79X1sn5r5sX129LEGk6Z9R-dd1iiIxpQkG4RPDRwttH7Wt8cqYFCzCiUl8dG1w?purpose=inline)

[24-7pressrelease.com](https://www.24-7pressrelease.com/press-release/515769/morfeu-ai-to-launch-genai-video-engine-laila-ai-powered-storytelling-app-at-web-summit-2024?utm_source=chatgpt.com)

I would keep the home screen relatively simple.

The main focus should be a prominent:

**What story would you like to bring to life?**

Below that, provide an input area where users can describe their ideas.

For example:

- A girl who discovers she can control time.
- A detective investigating murders in a futuristic Lagos.
- A fantasy world where humans are born with animal spirits.
- A romantic story about two people who keep meeting in different lifetimes.

The user can type or use voice input.

I'd also include:

- **Create a comic** – start a new project.
- **My stories** – access previously created projects.
- **Explore** – discover comics created by other users.
- **Inspiration** – story ideas for people who don't know what to create.

An important feature here is that the user shouldn't need a complete story idea to get started.

Someone could literally say:

"I want to make something about aliens, but I don't know what."

And StoryLua should be able to help.

# **3. The actual comic creation journey**

Let's use our imaginary boy and his living shadow as the example.

## **Stage A: Discover the story**

[無料のAI画像・動画生成と投稿コミュニティ | SeaArt AI](https://images.openai.com/static-rsc-4/seKVmX60fALWohKO2wiQsS9646p24GNUuRaN6aqvN758I3XP_4wovEUv0_XazusLMjsahjkImqiPYQ68NWx1ltkfCRYgbrJreMKtVubL0H19titVNl0Gr3Y3k8gD_fQn61O0_R1IR-zJMlvk-f5lXKuUNj84a-h9UFZYBoEnbc0?purpose=inline)

[seaart.ai](https://www.seaart.ai/ja/artWorkDetail/cv3u29le878c73cneg20?utm_source=chatgpt.com)

The user enters:

"I want to create a comic about a boy whose shadow is alive."

Instead of immediately generating a comic, StoryLua responds:

"That's an interesting concept! Imagine discovering that your shadow isn't just following you around, but is actually protecting you from something. Let's develop this idea."

Then StoryLua asks conversational questions.

**What kind of story are you imagining?**

- Dark fantasy
- Mystery and thriller
- Action and adventure
- Horror
- Comedy
- Something else

The user selects Dark Fantasy.

StoryLua continues:

"Nice! Should this be a story about a young boy discovering his abilities, or should he already know his shadow is alive?"

The user chooses discovery.

Then:

"How would you like the story to feel?"

- Dark and unsettling
- Emotional and mysterious
- Action-packed
- A mixture of these

The user chooses emotional and mysterious.

Notice something important: we're not asking the user to write a plot, create a synopsis or understand narrative structure.

We're asking questions that anyone can answer.

**What StoryLua does technically**

An LLM acts as a story development assistant.

It receives:

- The original user idea.
- Previous answers.
- Current story context.
- The current development stage.

It generates relevant follow-up questions and progressively builds a structured story concept.

At this stage, it should produce something like:

Story concept generated

**Title:** The Shadow Within

**Genre:** Dark Fantasy, Mystery

**Premise:** A 15-year-old boy discovers that his shadow has a consciousness of its own. What initially seems like an imaginary friend gradually becomes a terrifying revelation about his family's past.

**Tone:** Emotional, mysterious and unsettling.

**Central conflict:** The boy must discover why his shadow protects him and what happens if it stops.

This is an editable proposal, not a final decision. The user can approve or change it.

The user approves the concept or asks StoryLua to modify it.

## **Stage B: Develop the characters**

[Characters — J/Park](https://images.openai.com/static-rsc-4/wbTFS3E9jD6xDwKsdv0RVtziEaDHRs2kdUK_1hriZ4-JUAO2_fAxRtgoyoCatKEeei5VtXVE783asEO_I6ciyHj2FYLs_XxEj9E4jJ29NqhhG9o3kOykck_E269_lPc86aCFImswFuXCAD0wtZGwwzCmDVinVxcejPDFImYhcvU?purpose=inline)

[jasonlpark.squarespace.com](https://jasonlpark.squarespace.com/characters?utm_source=chatgpt.com)

This is a very important stage.

A comic is only as good as its characters. We need to help the user create characters without requiring them to know how character development works.

StoryLua could say:

"Every great story needs interesting characters. Let's create the boy at the centre of your story."

Then guide the user through simple questions.

**What should your main character look like?**

Rather than asking for a detailed artist's description, show visual options.

[Anime Teen boy, Dark Skin, Curly Hair, orange shir by ViniciusHibiki on DeviantArt](https://images.openai.com/static-rsc-4/5iPejReeT6uUc-bWx57YeSqIKtyiXdfnjb2ofiC8onluuSmWOVG1apoEYqfF_6Kivu862YFFIwtc2EIvsZjW_bFkV3_kLEEXzlGAHNzN2W7Np5iGvoYFCG8ZFBu71pfClMWjYVPEkN1ViQYTXxBvT9whvfyfqGoEQVggeOVRw_0?purpose=inline)

Casual teenager

[Courier Shaman | WEBTOON](https://images.openai.com/static-rsc-4/-m7aYOBggl0zy1WTTCozukql-4sdzxbn_WBllOpXVrUbqHxIp7K70IwsUfdIMgeemgcPZRHUv11If51PLTecIOXIZyHbF4rr-XMdB5rmJQvaulC00xZPt7EjvpF0xNzxJ3d-bWxY3d-Oy20nJEl_rWvSGqNAhO_edeI_ALQhtEs?purpose=inline)

Mysterious teenager

[電視動畫《放學後失眠的你》預定 2023 年開播 宣傳影片以及主要聲優名單同步公開《Insomniacs After School》 - 巴哈姆特](https://images.openai.com/static-rsc-4/4_2ig6ZLyOrjMdlCDXprA6MXtnwKt-XbREtycUYsmu4gfD8LDHfKv5Zjlk8He1hv2OVX9POGy26d6BHJRsb5BJGyRumJvLX4P8zklnl6AQIK02jqIUceWSuKfztA0gDnF5O7G94wrRsdsywVGIPJ69YjrGHDj3sUiSZ3vfqI4BI?purpose=inline)

Quiet intellectual

[Jayden 'J-Dunk' Carter - Character Life Simulation by Jabali AI](https://images.openai.com/static-rsc-4/EuQZlD35p758HjkNex_2H1e0KXU-nKDz1ujWzm2Ixam0UThoGark2U7rGJuKUhiLqCQRgluG7FsvRAQgingQXpBmiF6NGklTlvVv_zRkwChcA8qHTGG9W44ktujcKO9KXRuei4NBHEGrxshpKIJrhV0El1BlMkctB_XZ5ELQnpw?purpose=inline)

Athletic teenager

The user can select a direction, describe additional details, or upload a reference image.

StoryLua then helps develop:

- Name and age.
- Physical appearance.
- Personality.
- Strengths and weaknesses.
- Motivations.
- Fears.
- Background.
- Relationships.

The AI can propose missing details instead of making the user fill everything out.

### **Character generation**

Once the description is established, StoryLua generates character artwork.

But here's a feature I consider essential:

**Character identity locking.**

The character should have a saved visual reference that subsequent image generations use.

Otherwise, the same boy might have different hairstyles, faces, clothing and skin tones in different comic panels.

The user should be able to approve a character design and mark it as the official design.

They can also create supporting characters this way.

## **Stage C: Develop the plot**

Now we have a concept and characters.

It's time to build the actual story.

This is where StoryLua's storytelling intelligence becomes particularly important.

A non-writer might not understand:

- Three-act structure.
- Character arcs.
- Inciting incidents.
- Rising action.
- Climaxes.
- Resolution.

StoryLua should understand all of these, but the user shouldn't need to.

For example, it might say:

"Let's figure out what happens in your story. I have an idea for how we could start."

**Proposed story outline**

1. **The strange discovery**

   Our protagonist notices that his shadow moves independently of his body.
2. **The warning**

   His shadow saves him from an accident and attempts to communicate.
3. **The investigation**

   He discovers that his grandfather experienced the same phenomenon.
4. **The revelation**

   His shadow is connected to an ancient entity hunting his family.
5. **The confrontation**

   The boy must decide whether to trust his shadow or destroy it.

Proposed outline · 5 major story beats

Editable

The user can:

- Accept the proposed outline.
- Ask for a different direction.
- Change individual story events.
- Add their own ideas.
- Ask StoryLua to make it more exciting, emotional, darker or funnier.

The AI should maintain consistency with everything already established.

**Don't let the AI take complete creative control away from the user.**

StoryLua is a creative partner, not an author replacing the user.

## **Stage D: Turn the plot into chapters and scenes**

This is where the abstract story becomes something that can actually be illustrated.

For example:

**Chapter 1: The Other Shadow**

5 scenes · approximately 8 comic pages

**Scene 1 – An ordinary morning**

The boy wakes up, prepares for school and notices something unusual about his shadow.

**Scene 2 – Something is wrong**

His shadow appears to move independently while he stands completely still.

**Scene 3 – The warning**

On his way home, the shadow pulls him away from an approaching vehicle.

**Scene 4 – The encounter**

The boy tries to confront his shadow in his bedroom.

**Scene 5 – The message**

His shadow writes a warning on the wall: "Don't trust your family."

Now each scene has a purpose.

The user can open a scene and see its dialogue and actions.

For instance:

**Scene 3: The warning**

[「look at yuta and yuji having some wholesome bonding time cha」JUJUTSU KAISEN SUPREMACYの漫画](https://images.openai.com/static-rsc-4/V0JQDUfRKHsnVi5w5_ipYy0Soi7eqDsevyE8cLUoCG-66bTiOJUUjOHT8vr6sq3ydvluy3uNz6hO-y7jaYfAzENa-ZENOWag3Mbed43nB97l7MZatdPU8YxHyvGaVvB0cdRwpVrEst6g0739tveoXRTVMApbnuODCgoBjKCa_qM?purpose=inline)

[twiman.net](https://twiman.net/user/1069635336593117193/1366066028350902272?utm_source=chatgpt.com)

StoryLua generates:

- Scene description.
- Location.
- Characters present.
- Actions.
- Dialogue.
- Emotional tone.
- Important visual details.

The user can edit dialogue or ask StoryLua to rewrite the scene.

Once approved, it becomes ready for comic production.

## **Stage E: Generate the comic**

[Pax Series — Henrik Jonsson's Art](https://images.openai.com/static-rsc-4/DNRJvD4gr5PUFS3pACw3CjDMH9irANOe_G5Fs3YTHeNbb3l7cD3xPhk2xXJ_0nDi_dJeCxn01F7BiyMOojtS5cZh1oe2y1Aj8UKQ79QPAJ8fNMyPu6SNMhl6eCFN5swyJj1iZov4cregr2n7kPQUMXyt8C9XZnbv6nL8c4LSnUk?purpose=inline)

[The RED MOTHER Volume 3 Trade Paperback Jeremy Haun — JEREMY HAUN](https://images.openai.com/static-rsc-4/8QxdBTv8SAsAo5BJqrZZgk2gN_NIVp1SYOrpjzeZ9FRSZXwsDcxzGvhufY3MCXvhcWJjIwMzl9Pcf1FR_wq5m1T5QRBCa1YHNJ6x8TF-xZp_hIDao41TYUI2KIYt4BZc6vz8YeEiHgff-irYeKD_w60Lfz_psihB3oByuUNjjVg?purpose=inline)

[【AI漫画＃01】プロローグ編｜26年前に書いた物語を、AIで漫画にしてみた｜ MANGA PROTOCOL｜AI漫画制作記録](https://images.openai.com/static-rsc-4/krmr7JvQ8EFfv-mgLjSb6XBNsUZoBRFylN78NsKFhmuFsWtSb-IdHJccjs2Mkddk_B44g0yBHe0YfvUowJz2ZKn3cICVK7i0KfVOFBVUDdATt6IovcMYmrhdRjeHcxanJQxx06X8JUTwOOaEty7jrJ4Mb913ffpGAcZttYfOZFU?purpose=inline)

15

This is where we move from storytelling into visual production.

The user should have already selected an art style.

For example:

- Manga.
- Western comic.
- Webtoon.
- Cartoon.
- Semi-realistic graphic novel.

StoryLua takes an approved scene and converts it into individual panels.

Imagine Scene 3.

Instead of generating one random illustration, StoryLua creates a panel breakdown:

| Panel | Visual                       | Dialogue        |
| ----- | ---------------------------- | --------------- |
| 1     | Boy walking down the street  | None            |
| 2     | Shadow stretches unnaturally | None            |
| 3     | Car approaches from behind   | Horn sound      |
| 4     | Shadow pulls him backwards   | "What?!"        |
| 5     | Boy looks down at shadow     | "You... moved?" |

Each panel gets its own image-generation instruction.

The generated illustrations are assembled into a comic page with speech bubbles, sound effects and panel borders.

The user can regenerate individual panels without having to regenerate the entire page.

That last point is extremely important for controlling AI costs.

## **Stage F: The comic editor**

[Webtoon Maker for Vertical Comic Episodes | ComicsAI](https://images.openai.com/static-rsc-4/6294vAyjEuNp-8rdgAvmcNqtx7YMzg7cTL7CwD0eg7ahdb1cO0mXn8TMy4MdDYekxFktO1gwGTurE6EroiL7X100nQ79xlKJUhnJ1dLofOALep0U3-g-mxJWzMWyIeld_dI-4DKVQrS4brxuoojJ1nff_y1FOIiE15pRVkVolok?purpose=inline)

[comicsai.org](https://www.comicsai.org/en/webtoon-maker?utm_source=chatgpt.com)

Once generated, the user enters an editor.

I'd give them a few core capabilities:

- Replace or regenerate a panel.
- Edit dialogue.
- Change panel arrangement.
- Add or remove speech bubbles.
- Change a character's expression.
- Adjust background details.
- Add another panel.
- Regenerate an entire scene.

I would avoid building a full Photoshop-style editor initially.

The target user isn't an artist. They need simple controls and AI-assisted editing.

Finally, the user can export their comic as PDF or images, and eventually publish it to a StoryLua community.

# **4. The complete user story**

Now let's translate the experience into actual product requirements.

## **Epic: Guided comic creation**

**Primary user story**

> As someone with an idea for a comic but no writing or artistic experience, I want StoryLua to guide me through developing my idea, characters, plot and illustrations so that I can create a complete comic without needing professional creative skills.

Here are the supporting user stories I'd put into the product backlog.

| Feature              | User story                                               | Expected outcome                        |
| -------------------- | -------------------------------------------------------- | --------------------------------------- |
| Onboarding           | As a new user, I want to understand what StoryLua does.  | I can start creating without confusion. |
| Idea discovery       | As a user, I want to describe an incomplete idea.        | StoryLua helps me develop it.           |
| Story development    | I want AI suggestions for my story.                      | I get a coherent story concept.         |
| Character creation   | I want to create characters without knowing how to draw. | I get illustrated character profiles.   |
| Character management | I want my characters to look consistent.                 | Character references are preserved.     |
| Plot development     | I want help organizing my ideas into a story.            | I get a structured narrative.           |
| Scene creation       | I want my story broken into manageable scenes.           | I get scene descriptions and dialogue.  |
| Comic generation     | I want scenes converted into illustrated panels.         | I get sequential comic artwork.         |
| Comic editing        | I want to change specific parts of my comic.             | I can refine individual panels.         |
| Publishing           | I want to export and share my comic.                     | I can distribute my finished work.      |

### **Some important acceptance criteria**

These are things I'd consider non-negotiable.

**Story development**

- Users can start with incomplete ideas.
- AI asks relevant questions based on previous answers.
- Users can skip questions and accept AI suggestions.
- Users can edit generated concepts.
- Approved story decisions are preserved.

**Character creation**

- Each character has a structured profile.
- Each character has an approved visual reference.
- Generated images use the approved character reference.
- Updating a character's appearance doesn't silently overwrite previous approved artwork.

**Comic generation**

- Users can generate individual panels.
- Each panel maintains the correct scene and character context.
- Users can regenerate a panel independently.
- Dialogue and speech bubbles can be edited separately from the illustration.
- Failed image generations can be retried without losing the rest of the project.

**Project management**

- Users can save and resume projects.
- Every major creative stage has a saved state.
- Changes can be reviewed and reverted.
- Users can leave the app and return without losing progress.

# **5. Now let's discuss the technical architecture**

This is where things get interesting.

I wouldn't implement StoryLua as one enormous AI prompt that receives an idea and returns an entire comic.

That approach would be difficult to control, expensive, inconsistent and difficult to debug.

I'd build StoryLua as a collection of AI-powered workflows, each responsible for a particular creative task.

## **StoryLua system architecture**

**Flutter mobile application**

Screens · Editor · Project management · User interaction

**FastAPI backend**

Authentication · REST APIs · Validation · Project orchestration

**Story engine**

LLM · Plot · Characters · Scenes · Dialogue

**Image engine**

Image generation · References · Editing

**Job processing**

Celery · Redis · Retries · Queues

**Comic renderer**

Panels · Speech bubbles · Layout · Export

**Data and storage**

**PostgreSQL**

Projects, stories, characters, scenes, panels and users

**Object storage**

Generated images, references, exports and assets

I'd use the following stack for an initial implementation:

| Layer            | Technology                         |
| ---------------- | ---------------------------------- |
| Mobile           | Flutter                            |
| Backend          | FastAPI                            |
| Database         | PostgreSQL                         |
| ORM              | SQLModel / SQLAlchemy              |
| Background jobs  | Celery                             |
| Queue and cache  | Redis                              |
| Image storage    | Cloudflare R2                      |
| AI orchestration | Python                             |
| Story generation | LLM API or locally available model |
| Image generation | Image generation API               |
| Comic assembly   | Python imaging/PDF libraries       |

You don't need a complicated microservices architecture yet. A modular FastAPI application with background workers will be sufficient.

# **6. Technical flow: What happens behind the scenes?**

Let's connect each user-facing stage to the backend.

## **A. User submits an idea**

The user types:

"I want to create a comic about a boy whose shadow is alive."

Flutter sends:

`POST /api/v1/stories`

Example request:

```
{
  "title": "Untitled Story",
  "initial_idea": "A boy whose shadow is alive",
  "creation_mode": "guided"
}
```

FastAPI:

- Authenticates the user.
- Creates a story project.
- Saves the original idea.
- Sets the project status to `DISCOVERY`.
- Starts the story development workflow.

The backend calls the LLM with a system instruction defining its role as a creative storytelling assistant.

The model returns structured data, not just plain text.

Example:

```
{
  "premise": "A boy discovers...",
  "genre": ["dark fantasy", "mystery"],
  "tone": ["emotional", "mysterious"],
  "protagonist": {
    "suggested_age": 15
  },
  "questions": [
    {
      "question": "How old should the boy be?",
      "type": "choice",
      "options": ["10-13", "14-17", "18+"]
    }
  ]
}
```

Flutter displays the question.

The user's response is sent back to the backend.

`POST /api/v1/stories/{story_id}/discovery/responses`

The LLM receives the updated context and decides what question or suggestion comes next.

This continues until the story concept is sufficiently developed.

**Important:** Don't make the LLM conversation itself your source of truth. Save every answer and approved decision in PostgreSQL.

## **B. Character development**

When the user moves to character creation:

`POST /api/v1/stories/{story_id}/characters`

The backend sends the story context to the LLM.

The LLM generates a structured character profile.

Example:

```
{
  "name": "Ethan",
  "age": 15,
  "personality": {
    "traits": [
      "curious",
      "introverted",
      "observant"
    ],
    "strengths": ["intelligence"],
    "weaknesses": ["fear of abandonment"]
  },
  "appearance": {
    "hair": "short curly black hair",
    "eyes": "dark brown",
    "clothing": "oversized dark hoodie"
  }
}
```

The profile is saved.

Next, the image generation workflow starts.

The backend creates an image-generation prompt using:

- Character appearance.
- Art style.
- Character age.
- Clothing.
- Pose.
- Reference constraints.

The image model generates a character image.

The result is uploaded to R2 and its URL is saved in PostgreSQL.

The user sees the generated character and can approve or regenerate it.

Once approved, mark that image as the character's canonical visual reference.

## **C. Story and plot development**

When the user approves the story concept, the backend starts the plot development workflow.

`POST /api/v1/stories/{story_id}/outline/generate`

The LLM receives:

- Approved premise.
- Genre.
- Tone.
- Character profiles.
- Character motivations.
- World-building information.
- User preferences.

It generates a structured outline.

For example:

```
{
  "acts": [
    {
      "name": "Act 1",
      "purpose": "Introduction",
      "beats": [
        {
          "title": "The discovery",
          "description": "..."
        }
      ]
    }
  ]
}
```

The user can edit individual story beats.

When approved, the outline becomes the basis for chapter and scene generation.

## **D. Scene generation**

The backend takes the approved outline and generates chapters and scenes.

I'd introduce a dedicated scene-generation agent or workflow.

Its job is to turn abstract plot points into visual, sequential storytelling.

A scene should have structured information like:

```
{
  "title": "The warning",
  "location": "City street",
  "characters": ["Ethan"],
  "events": [
    "Ethan walks home",
    "His shadow moves independently",
    "A car approaches",
    "The shadow pulls him backwards"
  ],
  "dialogue": [
    {
      "character": "Ethan",
      "text": "What just happened?"
    }
  ],
  "emotional_tone": "fear and confusion"
}
```

The scene is saved and marked as ready for storyboard generation.

## **E. Storyboard and panel generation**

This is arguably one of the most important technical components in StoryLua.

You need a storyboard engine.

Its responsibility is to convert scenes into a sequence of visually coherent panels.

The storyboard engine should understand:

- What is happening in each panel.
- Which characters are present.
- Where each character is positioned.
- Camera angle.
- Facial expressions.
- Character actions.
- Background.
- Dialogue.
- Continuity with preceding panels.

For example, a five-panel scene becomes five separate panel records.

Each panel receives its own generation specification.

```
{
  "panel_number": 1,
  "scene_id": "scene_123",
  "camera_angle": "wide shot",
  "description": "Ethan walking home",
  "characters": ["character_123"],
  "expression": "neutral",
  "dialogue": [],
  "continuity_notes": "Evening, city street"
}
```

The user approves the storyboard before expensive image generation begins.

This is important because changing a storyboard is cheaper than regenerating multiple images.

## **F. Image generation**

Now we have the visual instructions.

The image generation worker:

- Loads the panel specification.
- Retrieves approved character references.
- Retrieves the art-style reference.
- Builds the generation prompt.
- Calls the image model.
- Uploads the resulting image to R2.
- Updates the panel record.

This should run as a background job.

For example:

`POST /api/v1/scenes/{scene_id}/generate-panels`

The API immediately returns a job identifier.

Flutter can poll:

`GET /api/v1/jobs/{job_id}`

Or, preferably, receive progress updates using WebSockets.

**Example generation progress**

Generating Chapter 1

Processing

3 of 5 panels completed

Panel 1 generated

Panel 2 generated

Panel 3 generated

Panel 4 generating...

Panel 5 waiting

I would use Celery with Redis for this.

You can generate several panels concurrently, but enforce a concurrency limit to manage API costs and provider rate limits.

## **G. Comic assembly**

One thing I would deliberately separate from AI image generation is comic assembly.

**You don't necessarily need AI to create the final comic page.**

You can programmatically assemble it.

For example:

- Place images into predefined panel layouts.
- Draw panel borders.
- Add speech bubbles.
- Add dialogue.
- Add sound effects.
- Add page numbers.
- Export pages.

A Python rendering service can handle this.

You could use Pillow for image composition and ReportLab for PDF export.

This gives you much greater control over layout and makes dialogue corrections cheap. You don't have to regenerate an illustration just because someone wants to change a sentence.

# **7. How I'd structure the database**

Since StoryLua is a creative production platform, I'd organize the database around projects and their creative assets.

Here's a suggested initial data model:

A few additional tables I'd introduce as the application grows:

- `world_building`: locations, rules, historical events and other world information.
- `story_conversations`: user and AI messages.
- `story_versions`: revision history.
- `art_styles`: reusable visual style definitions.
- `generation_usage`: model usage, costs and token/image consumption.
- `comic_exports`: export history and generated files.

One design decision: use JSONB for flexible AI-generated profiles and specifications, but retain relational columns for important entities, relationships, ownership and statuses.

Don't put your entire application into one enormous JSON column.

# **8. The most important challenge: maintaining consistency**

I want to spend some time on this because it's probably one of the hardest problems you'll encounter.

Imagine this:

You generate a character named Ethan.

He has:

- Short curly black hair.
- Dark brown eyes.
- A black hoodie.
- A distinctive scar above his left eyebrow.

You generate the first comic panel. Everything looks correct.

Then you generate the second panel.

Suddenly, Ethan has straight hair, a different hoodie and no scar.

This is one of the biggest challenges of AI-generated comics.

A normal text-to-image prompt isn't enough to guarantee consistency.

I'd build a dedicated **Character and Visual Continuity System**.

[Leon - AnyKoma Character](https://images.openai.com/static-rsc-4/olscVzMH32QYwt1j6saVCru9OPjG2LwHlOEd5h32XCK_FZr0PLl0y_m-Lh3_QGig6HVwKhll80NSXseiW7guuMp-5LZE9k_rwTd7f78Ub7Xl_5FXrCUI3IGFhp2gOP5H25v2kgbyGOy6ezJDeL9aQvVrDRHw2f6LkX9-9Yo2Oog?purpose=inline)

[anykoma.com](https://anykoma.com/s/character/ih0lb0nGlRyeVFqPrMIi?utm_source=chatgpt.com)

It would maintain:

**Character visual bible**

The official appearance of every character.

**Character reference images**

Approved images used to guide subsequent generations.

**Art direction bible**

The comic's illustration style, color palette, lighting and rendering style.

**Scene continuity**

What characters are wearing, where they are standing, their expressions and the environment.

**Panel continuity**

References to previous panels when generating the next panel.

For example, when generating Panel 4, the image worker shouldn't just receive the description of Panel 4.

It should also receive relevant context from Panels 1–3.

Depending on the image model, you can use reference-image conditioning, image editing, character reference features or other supported identity-consistency techniques.

This won't guarantee perfect consistency, but it gives you a much stronger foundation.

# **9. How the AI agents should work together**

I would avoid creating a separate autonomous AI agent for every tiny feature.

Instead, think of them as specialized AI workflows with clearly defined responsibilities.

## **StoryLua AI creative engine**

**Story orchestrator**

Manages workflow, context and stage transitions

**Story discovery**

Idea development and questioning

**Character designer**

Character profiles and descriptions

**Plot architect**

Story arcs and plot structure

**Scene writer**

Scenes, actions and dialogue

**Storyboard designer**

Panel breakdown and composition

**Visual director**

Art direction and visual continuity

**Image generation and comic rendering**

Produces the actual comic assets

The orchestrator is particularly important.

It knows the current project stage, what has been approved, what is still pending and what the next operation should be.

For example, it shouldn't allow comic generation to proceed if the user hasn't approved a storyboard.

It should also know when a user requests a change that affects downstream content.

Suppose the user changes Ethan's age from 15 to 25.

The system should identify that this may affect his appearance, dialogue, character relationships and potentially the story.

It shouldn't blindly regenerate everything. It should identify affected assets and ask the user what they want updated.

# **10. The workflow as a state machine**

I'd explicitly model the creative journey as a state machine.

Each stage should have a status such as:

- `NOT_STARTED`
- `IN_PROGRESS`
- `AWAITING_APPROVAL`
- `APPROVED`
- `REVISION_REQUESTED`
- `FAILED`

This allows the user to move between stages without losing progress.

It also makes your backend much easier to reason about.

# **11. What should you actually build first?**

Here's where I'd be careful.

StoryLua can become a very large product. Story development, AI illustrations, video generation, comic editing, publishing and community features could easily become multiple products.

I wouldn't attempt all of them at once.

I'd build an MVP that proves one central hypothesis:

**Can someone with no storytelling or artistic experience use StoryLua to create a comic they are genuinely proud of?**

Recommended MVP scope

**Build these first**

Guided idea discovery

Story concept development

Character creation and references

Plot, chapters and scenes

Storyboard generation

AI-generated comic panels

Basic comic editor and PDF export

**Leave these for later**

- AI video generation.
- Voice acting and animation.
- Social networking and creator communities.
- Collaborative story writing.
- Advanced illustration editing.
- Complex publishing and monetization systems.

### **I'd build it in this order**

| Development phase | Main deliverable                               |
| ----------------- | ---------------------------------------------- |
| Phase 1           | Project management and guided story discovery  |
| Phase 2           | Character and story development                |
| Phase 3           | Chapter, scene and storyboard generation       |
| Phase 4           | Image generation and character consistency     |
| Phase 5           | Comic editor and PDF export                    |
| Phase 6           | User testing, cost optimization and refinement |

### **A note about your AI costs**

Since you've previously been concerned about building StoryLua without a large AI budget, I'd make cost control a fundamental part of the architecture.

A few decisions I'd make from day one:

- Use inexpensive text models for simple conversational interactions.
- Reserve stronger reasoning models for plot development and complex story revisions.
- Don't generate images automatically whenever a user changes a sentence.
- Generate character references once and reuse them.
- Allow users to regenerate individual panels rather than entire pages.
- Cache approved story outputs.
- Track the cost of every AI operation per project.
- Put image generation behind a queue so you can control concurrency.

Most importantly, let users develop and refine their stories before spending money on illustrations.

# **12. One product decision I really want to emphasize**

I think StoryLua should have two distinct experiences.

[Wika par Olivier Ledroit - Planche originale](https://images.openai.com/static-rsc-4/z8W_yhiGFlueo5JOk9YT54c43BTPi5sxwll5ujWTay79eM9985PMoRuKEbl_zcwi7zvlrduT4Df7YQvxY_YCmASyZzmXIyVTh0uRbLfDwwr45nhJYIFKYZpicw1dp67GVxzkwGoKur-5vMDV0LIIym0hsnOTp4_U5BXIVA7pWew?purpose=inline)

[2dgalleries.com](https://www.2dgalleries.com/art/wika-76136?utm_source=chatgpt.com)

**Guided creation**

Your primary experience

The user has an idea, but needs help developing it. StoryLua acts as a creative partner, asking questions, suggesting ideas and guiding them through the entire process.

[Sequential Storytelling](https://images.openai.com/static-rsc-4/qgiMD2noQPvxQjEhKBCjfvqz0upc-7gIEPIxqbh7U_MYaBrgZ3D4gk5xw-uoS2yDmqh_PiGQMHvGQ2gbkOtpcRb0y2w4sozUdhlkAlWTdM1hQjnwhDcu2kMSobejPIt8tUWX1FkJYQUS6GWsXQac-W_elbWnNlKD1VQlXGBU8zY?purpose=inline)

[howtodrawcomicsacademy.com](https://www.howtodrawcomicsacademy.com/vault/categories/sequential-storytelling?utm_source=chatgpt.com)

**Advanced creation**

For users who already know how to write stories. They can provide their own scripts, characters, scene descriptions and storyboards, then use StoryLua for illustration and comic production.

Why?

Because not everybody needs the same level of assistance.

Someone who has never written a story needs guidance.

Someone who has already written a 200-page novel might only need help turning it into a comic.

You don't want to make experienced creators go through unnecessary questions.

**My strongest recommendation:** Make guided creation the default experience, but never make it compulsory.

# **13. The real product philosophy**

There's something I find particularly interesting about this idea.

Most AI creative applications are built around the assumption that the user knows what they want and simply needs AI to produce it.

But StoryLua can approach the problem differently.

Consider these two experiences:

Traditional AI comic generator

User: "Create a comic about a boy and his shadow."

AI: Generates a comic.

StoryLua

User: "I have an idea about a boy and his shadow."

StoryLua: "Interesting! What if his shadow is actually protecting him from something? Let's explore that."

User: "I like that."

StoryLua: "Great. What kind of world should this happen in?"

And together, they gradually create something much richer than the initial idea.

That's the differentiation I'd pursue.

You're not just building an image-generation application. You're building a system that helps people think creatively, develop narratives and express their imagination through visual storytelling.

And I think that's a much more interesting problem to solve.

**Where I'd take our next design session:** Let's design the actual StoryLua mobile app screen by screen, starting from the home screen and following our imaginary first-time user all the way through creating their first comic.  Design StoryLua's screens and navigation