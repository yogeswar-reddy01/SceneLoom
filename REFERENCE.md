# Original SceneLoom workflow and reference review

SceneLoom's original design uses a lime monogram, a story gallery with a Telugu feature, a separate creation form, numbered shot navigation and editable multilingual cards. Its illustrations come from local shader renders. No reference branding, interface code, scripts, photos or footage were used.

## What the reference describes

I reviewed the [public site](https://aituber.app/), the [faceless creation guide](https://help.aituber.app/en/article/faceless-videos-wxwqa4/), the [voice picker](https://help.aituber.app/en/article/how-to-choose-a-voice-1ccng72/), and the [language guide](https://help.aituber.app/en/article/how-to-make-videos-in-other-languages-79dsbh/). Their workflow combines an idea or script with generated or selected media, narration, and captions. The [editor guide](https://help.aituber.app/en/article/how-the-video-editor-works-z5ejp9/) describes reopening projects from a library and working on a timeline. The [editing guide](https://help.aituber.app/en/article/what-can-i-edit-after-my-video-is-generated-1ayytr5/) and [deletion guide](https://help.aituber.app/en/article/how-to-delete-a-video-105cigj/) describe limits on script changes and permanent deletion. The authenticated dashboard was inaccessible to my web reader. I used the supplied feature list for project requirements.

## What SceneLoom changes

- The local project dashboard has search, status filters and recoverable Trash. Each save or export creates a separate revision. The browser editor can change narration text after rendering.
- Narration and subtitle languages are independent. English and Telugu each have three synchronized subtitle tracks and clean export options. English narration with Hindi subtitles is supported.
- Original 3D scenes run locally. Previously rendered shots can be reused. The template registry starts with a faceless explainer. The site includes saved lighting colors, four caption highlight options, three sizes and three positions.
- Local Qwen is the default. The optional Google writer uses a user-confirmed Free Tier project and two specific Flash-Lite model choices. [Google pricing](https://ai.google.dev/gemini-api/docs/pricing) differentiates billing tiers. [Google billing documentation](https://ai.google.dev/gemini-api/docs/billing) explains how projects change tiers. SceneLoom cannot verify billing from a key. No paid video or speech API is integrated.

## Scope

The current release is for vertical 1080p explainers. There is no avatar, song-driven video, autonomous posting, social login, or stock-media search. The renderer supports defined objects and movement controls. It cannot invent arbitrary photorealistic 3D subjects from free-form prompts. New topic quality depends on source coverage, model output and the available shots. AI source checks are fallible. The first gold example uses a researched editorial script, with scientific imagery that is intentionally schematic. There is no promise of a one-to-three-minute render.
