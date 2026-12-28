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

export const landingTitle = "Welcome to AI-Dress Designer!";

export const landingText = "Rate dresses with a slider and let the AI improve them step by step. What would you like to do?";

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
