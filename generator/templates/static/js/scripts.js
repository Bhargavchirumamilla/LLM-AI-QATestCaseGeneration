// Wait until the DOM is fully loaded
document.addEventListener("DOMContentLoaded", () => {
    // Get the Copy button
    const copyButton = document.getElementById("copy-assertions-btn");

    // Check if the Copy button exists
    if (copyButton) {
        // Attach the click event listener
        copyButton.addEventListener("click", copyAssertions);
    }
});

// Function to copy text from the textarea
function copyAssertions() {
    // Get the textarea containing the generated assertions
    const textarea = document.getElementById("generated-assertions");

    if (textarea) {
        // Copy the text to the clipboard
        navigator.clipboard.writeText(textarea.value).then(() => {
            // Change the button text to indicate success
            const copyButton = document.getElementById("copy-assertions-btn");
            if (copyButton) {
                copyButton.innerText = "Copied!";
                // Reset the button text after 2 seconds
                setTimeout(() => {
                    copyButton.innerText = "Copy";
                }, 2000);
            }
        }).catch(err => {
            // Log any errors during the copy process
            console.error("Failed to copy text: ", err);
        });
    } else {
        console.error("Textarea with ID 'generated-assertions' not found.");
    }
}
