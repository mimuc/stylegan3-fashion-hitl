export const taskIntro = `

An AI dress designer will be your creative partner in crafting unique dresses, like the examples shown below.
Starting from an original dress, the AI will imagine eight enhanced designs. Your role is to guide its
creativity by using a slider to rate how good each enhanced design is compared to the original. Then the next eight optimized dresses will show up and you have to rate them again,
helping the AI refine its ideas in a loop until you are satisfied.`;


export const taskSteps2 = [

  "Compare the target and the newly designed dress. Rate with the similarity with the slider.",
  "After 8 ratings, the AI updates and shows new design versions 👗.",
  "At first, dresses are random; later, they get more accurate.",
  "A loading circle means that a new iteration starts: The AI stylist is searching in a big room full of dresses for 8 new ones -  it takes a few seconds.",
  "We recommend doing about 5-14 iterations for each application task.",
  "In the last task, describe your dream dress in text form and rate it as before.",
  "Scroll down and try it. On the next page, the actual application test starts 😊."

];

export const tutorialText = [

  `Welcome to the Tutorial - first, we want you to read the instructions carefully. Please provide feedback about AI-designed dresses using the slider to tell how similar the enhanced dresses are to the original. According to your feedback, the AI running in the background will improve the enhanced dresses iteratively. You can click the "I'm satisfied" button to terminate if you think the dress is similar to the original one.`

];



export const ratingText = [`

Please provide feedback about AI-designed dresses using the slider to tell how similar the enhanced dresses are, compared to the original 👗. According to your feedback, the AI running in the background will improve the enhanced dresses iteratively. You can click the "I'm satisfied" button to terminate if you think the dress is similar to the original one.`



]

export const welcomeText = [

  `An AI dress designer will be your creative partner in crafting unique dresses, like the examples below 👗. The AI will imagine a range of enhanced designs starting from an original dress. Your role is to guide its creativity by using a slider to rate how good each enhanced design is compared to the original, helping the AI refine its ideas step by step. According to your feedback, the AI running in the background will improve the enhanced dresses iteratively. You can click the "I'm satisfied" button to terminate if you think the dress is similar to the original one. In total, you will be designing 10 different dresses.`

];



export const welcomeThanks = [

  `Thanks for taking part in our study! 🎉`

];



export const YourDone = [

  `Congratulations on your creativity 🎨 🖼️ - you're done with the application tasks!`

];



export const navigateToCompletedText = `You have completed all tasks 🎉!`;

export const buttonStartText = "Start";

export const textTargetDress = "Target Dress";

export const textNewDress = "Newly Generated Dress";



export const confirmSatisfiedQuesion = "Are you sure you are satisfied with the current results?";

export const confirmSatisfiedButtonCancel = "Cancel";

export const confirmSatisfiedButtonConfirm = "Confirm";



export const textTaskStatementTarget = "How similar is the newly generated dress to the target dress?";

export const textTaskStatementFree = "How similar is the newly generated dress to the envisioned dress described in your text?";





export const textRatingAgree = "Strongly Agree";

export const textRatingDisagree = "Strongly Disagree";

export const diverse = "Explorative";

export const attribute = "Attribute matches";

export const strict = "Strict";

export const veryStrict = "Narrow";



export const buttonSubmitFeedback = "Submit Feedback";

export const buttonConfirmSatisfied = "I am Satisfied";

export const describeDress = "Example dress description: A green dress with short sleeves, a V-neckline, a flowy knee-length skirt, and a light floral pattern.";



export const pleaseRateImage = "Rate the similarity of the Newly Generated Dress to the target dress";

export const textTask = "Please envision a dress. Describe it here in a few sentences, then hit the save button. Next, rate the images with the slider until you are satisfied with how closely the newly designed dress matches your envisioned dress. When you are satisfied, hit the 'I am satisfied' button.";



export const completeInstruction = ["Thanks for clicking the button above! Please complete the second part of the questionnaire 📝 😊! To do so, scroll down and click on the black button in the lower right corner of the main window to continue with the questions about the application."];

export const landingName = "AI-Dress Designer";

export const landingTitle = "Design a dress with a slider";

export const landingText = "You rate how close a generated dress comes to the one you have in mind. The AI learns from your ratings and creates the next dresses. No text prompt needed.";

export const landingNav = [
  { href: "#try", text: "Try it" },
  { href: "#example", text: "Example" },
  { href: "#method", text: "How it works" },
  { href: "#findings", text: "Findings" },
  { href: "#team", text: "Team" },
];

export const codeUrl = "https://github.com/mimuc/stylegan3-fashion-hitl";

export const buttonTryIt = "Try it";

export const buttonCode = "Code on GitHub";

export const ideaTitle = "You know it when you see it";

export const ideaText = [
  "Online shops offer more dresses than anyone can look through. Generative AI adds endless further variations, but you have to describe what you want in a text prompt, and many people find that hard.",
  "In this research project, we look at another way. Judging whether a dress comes close to what you want is easy, even when describing it is not. So we let people rate, and an optimization method finds out what they are looking for.",
];

export const tryTitle = "Try it";

export const exampleTitle = "One search, step by step";

export const exampleText = "This is a real run from our study. The participant was asked to get as close as possible to the target dress and rated each generated dress from 0 to 100. Move the slider to follow the search.";

// Ratings of the run in public/landing/run-<iteration>-<image>.webp. The participant chose the only dress of the last iteration.
export const exampleRatings = [
  [3, 2, 2, 2, 2, 100, 0, 9],
  [85, 6, 92, 88, 5, 68, 31, 90],
  [98, 62, 76, 40, 93, 2, 28, 94],
  [97, 95, 70, 71, 94, 80, 61, 17],
  [39, 24, 99, 1, 27, 2, 63, 2],
  [null],
];

export const methodTitle = "How it works";

export const methodSteps = [
  { title: "Generate", text: "A StyleGAN3 model creates eight dresses. We trained it on photos from FEIDEGGER, a public dataset by Zalando Research. The first eight dresses are random." },
  { title: "Rate", text: "You see one dress after the other and set a slider between \"very different\" and \"almost identical\". You compare it with a target dress or with a dress you imagine." },
  { title: "Learn", text: "Bayesian optimization uses your ratings to choose the next eight dresses. The higher you rate, the closer it searches around the dresses you liked." },
];

export const methodRepeat = "These three steps are one iteration. They repeat until you are satisfied, for up to 15 iterations.";

export const findingsTitle = "What we found";

export const findingsText = "We tested the tool in an online study. Each participant searched for nine target dresses and one dress of their own.";

export const findingsNumbers = [
  { value: "18", text: "people took part and rated 8,957 dresses" },
  { value: "45", text: "ratings on average until they were satisfied, in successful searches" },
  { value: "4.8", text: "minutes on average for one dress" },
  { value: "13 of 18", text: "tended to agree that the search took too long" },
];

export const findingsLists = [
  { title: "What worked", items: ["On average, the dresses became more similar to the target over the iterations.", "Participants found the tool easy to learn.", "They tended to find the slider less stressful than typing a prompt."] },
  { title: "What needs work", items: ["The search has to become faster.", "Participants felt only moderately in control.", "Unusual details, such as decorations, are hard to reach."] },
];

export const teamTitle = "Team";

// Researchers of the project, shown in this order
export const team = [
  { name: "Sven Mayer", role: "Human-AI Interaction, TU Dortmund University", url: "https://haii.cs.tu-dortmund.de/" },
];

export const resourcesTitle = "Resources";

export const resources = [
  { name: "Source code", role: "Website, optimization, and image generator", url: codeUrl },
  { name: "FEIDEGGER", role: "Dataset by Zalando Research", url: "https://github.com/zalandoresearch/feidegger" },
  { name: "StyleGAN3", role: "Image generator by NVIDIA", url: "https://github.com/NVlabs/stylegan3" },
];

export const imprintText = "Imprint";

export const imprintUrl = "https://haii.cs.tu-dortmund.de/imprint/";

export const rateTitle = "Match a Target Dress";

export const freeTitle = "Free Exploration";

export const landingOptions = [
  { path: "/rate", title: rateTitle, text: "Get a random target dress from our study and guide the AI until the generated dress looks like it." },
  { path: "/free", title: freeTitle, text: "Describe a dress you have in mind and guide the AI towards it." },
  { path: "/study", title: "Full Study", text: "Go through the complete study: a tutorial, nine target dresses, and one dress of your own." },
];

export const standaloneDone = "Your dress is done 🎉!";

export const buttonTryAgain = "Try again";

export const buttonBackToStart = "Back to start";

export const generatorError = "The new dresses could not be generated. Please wait a moment and try again.";

export const generatorStatusText = {
  checking: "Checking the AI designer ...",
  loading: "The AI designer is starting up. This can take a moment ...",
  error: "The AI designer is currently offline. This page keeps trying to reach it ...",
};
