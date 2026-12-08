/* General */
// Listen for the play/pause button click
document
  .getElementById("play-pause-button")
  .addEventListener("click", onPlayPauseButtonClick);

// Listen for the volume slider
document
  .getElementById("volume-slider")
  .addEventListener("input", onVolumeSliderChange);

let audioContext;
let rainSoundBuffer;
let rainSource;
let gainNode;
let thunderBuffers = {};
let bellBuffer;
// Whether the rain is (supposed to be) playing
let isPlaying = false;
// Thunders and bell are only downloaded the first time we press play
let extraSoundsRequested = false;
// The volume fade in progress. We keep track of it ourselves because Firefox
// does not update gain.value while a ramp is running
let fade = { from: 0, to: 0, start: 0, end: 0 };

onload = function () {
  audioContext = new (window.AudioContext || window.webkitAudioContext)({
    latencyHint: "playback",
  });
  gainNode = audioContext.createGain();
  gainNode.connect(audioContext.destination);

  // Set the initial volume to 0 for a fade-in effect
  gainNode.gain.setValueAtTime(0, audioContext.currentTime);

  // Load the rain in memory
  loadAudioFile(
    "/media/sounds/calpo_rain.ogg",
    (buffer) => {
      rainSoundBuffer = buffer;

      // Play was pressed before the rain finished loading
      if (isPlaying && !rainSource) {
        startRainSound();
      }
    },
    // Without rain there is nothing to play (Safari and every iOS browser
    // older than 18.4 can not decode ogg)
    () => (document.getElementById("audio-error").hidden = false)
  );

  // Phones pause the audio when the browser goes to the background
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && isPlaying) {
      resumeAudio();
    }
  });

  // Create the HTML elements
  createDroplets();
  createClouds();

  // Play thunder sounds
  playThunderSounds();

  // Play the bell sound every hour
  playBellSoundEveryHour();
};

/* Audio */
function loadExtraSounds() {
  if (extraSoundsRequested) {
    return;
  }
  extraSoundsRequested = true;

  for (let i = 0; i <= 10; i++) {
    loadAudioFile(
      thunderSounds[i].file,
      (buffer) => (thunderBuffers[i] = buffer)
    );
  }
  loadAudioFile(
    "/media/sounds/church_bell.mp3",
    (buffer) => (bellBuffer = buffer)
  );
}

function loadAudioFile(url, callback, onError) {
  fetch(url)
    .then((response) => response.arrayBuffer())
    .then((data) => audioContext.decodeAudioData(data))
    .then((buffer) => callback(buffer))
    .catch((err) => {
      console.error(url, err);
      if (onError) {
        onError(err);
      }
    });
}

// Browsers keep the audio context suspended until the user interacts, and iOS
// interrupts it when the browser goes to the background
function resumeAudio() {
  if (audioContext.state !== "running") {
    audioContext.resume().catch((err) => console.error(err));
  }
}

// The volume right now, also in the middle of a fade
function currentVolume() {
  const now = audioContext.currentTime;
  if (now >= fade.end) {
    return fade.to;
  }
  const progress = (now - fade.start) / (fade.end - fade.start);
  return fade.from + (fade.to - fade.from) * progress;
}

function onVolumeSliderChange(event) {
  // When paused the volume stays at 0, startRainSound will fade to the slider
  if (!isPlaying) {
    return;
  }

  fadeVolume(document.getElementById("volume-slider").value / 100, 0);
}

function onPlayPauseButtonClick() {
  if (!isPlaying) {
    isPlaying = true;

    resumeAudio();
    loadExtraSounds();
    startRainSound();
    this.classList.remove("play");
    this.classList.add("pause");
    this.setAttribute("aria-label", "Pausar");
    startDroplets();
  } else {
    isPlaying = false;
    stopRainSound();
    this.classList.remove("pause");
    this.classList.add("play");
    this.setAttribute("aria-label", "Reproducir");
    stopDroplets();
  }
}

function startRainSound() {
  // Still loading, the load callback will call us again
  if (!rainSoundBuffer) {
    return;
  }

  rainSource = audioContext.createBufferSource();
  rainSource.buffer = rainSoundBuffer;
  rainSource.loop = true;
  rainSource.connect(gainNode);
  rainSource.start(0);

  fadeVolume(document.getElementById("volume-slider").value / 100, 1000);
}

function stopRainSound() {
  if (!rainSource) {
    return;
  }

  // Forget the source right away, so pressing play during the fade out starts
  // a new one
  const stoppingSource = rainSource;
  rainSource = null;

  fadeVolume(0, 1000, () => {
    stoppingSource.stop();
  });
}

// Go from the current volume to another one in duration milliseconds
function fadeVolume(to, duration, callback) {
  let from = currentVolume();
  let startTime = audioContext.currentTime;
  let endTime = startTime + duration / 1000;
  gainNode.gain.cancelScheduledValues(startTime);
  gainNode.gain.setValueAtTime(from, startTime);
  gainNode.gain.linearRampToValueAtTime(to, endTime);
  fade = { from: from, to: to, start: startTime, end: endTime };

  if (callback) {
    setTimeout(callback, duration);
  }
}

/* Rain */
function stopDroplets() {
  let droplets = document.querySelectorAll(".droplet");

  droplets.forEach(function (droplet) {
    // Define the event listener function
    const onIteration = function () {
      droplet.style.animation = "none";

      // Remove the event listener using the same function reference
      droplet.removeEventListener("animationiteration", onIteration);
    };

    // Listen for the end of the iteration
    droplet.addEventListener("animationiteration", onIteration);
  });
}

function startDroplets() {
  let droplets = document.querySelectorAll(".droplet");
  const originalAnimation = "dropletAnimation 0.8s linear infinite";

  droplets.forEach(function (droplet) {
    // Reapply the original animation
    droplet.style.animation = originalAnimation;

    // Reset the animation delay and duration
    droplet.style.animationDelay = Math.random() * 5 + "s";
    droplet.style.animationDuration = 0.4 + Math.random() * 0.3 + "s";
  });
}

function createDroplets() {
  let droplet;
  let counter = 100;
  let fragment = document.createDocumentFragment();
  let rainContainer = document.getElementById("rain-container");

  // Create counter divs inside rain-container with class droplet
  for (let i = 0; i < counter; i++) {
    droplet = document.createElement("div");
    droplet.classList.add("droplet");

    // Modify the left position randomly
    droplet.style.left = Math.random() * 110 + "%";

    // Append the droplet to the rain-container
    fragment.appendChild(droplet);
  }

  rainContainer.appendChild(fragment);
}

/* Clouds */
function createClouds() {
  let cloud;
  let counter = 5;
  let fragment = document.createDocumentFragment();
  let cloudContainer = document.getElementById("cloud-container");

  for (let i = 0; i < counter; i++) {
    cloud = document.createElement("div");
    cloud.classList.add("cloud");

    // Modify the left position randomly
    cloud.style.left = -80 + Math.random() * 150 + "%";

    // Adjust the animation delay and duration randomly
    cloud.style.animationDelay = Math.random() * 5 + "s";
    fragment.appendChild(cloud);
  }

  cloudContainer.appendChild(fragment);
}

/* Lightning */
function flashLightning(duration = 0.1, iterations = 5) {
  let lightningSky = document.getElementById("lightning-sky");

  // Set the full animation shorthand property
  lightningSky.style.animation = `lightningAnimation ${duration}s linear ${iterations}`;

  // Reset the animation at the end
  setTimeout(() => {
    lightningSky.style.animation = "none";
  }, duration * iterations * 1000); // Convert seconds to milliseconds
}

/* Thunder */
function playThunderSound() {
  let randomNumber = Math.floor(Math.random() * 11);
  let thunderSound = thunderSounds[randomNumber];
  let thunderBuffer = thunderBuffers[randomNumber];

  if (thunderBuffer) {
    // Play the thunder
    let thunderSource = audioContext.createBufferSource();
    thunderSource.buffer = thunderBuffer;
    thunderSource.connect(gainNode);
    thunderSource.start(0);
    flashLightning(thunderSound.duration, thunderSound.lightnings);
  }
}

function playThunderSounds() {
  if (isPlaying) {
    playThunderSound();
  }

  let minDelay = 60 * 1000;
  let maxDelay = 180 * 1000;
  let delay = Math.floor(Math.random() * (maxDelay - minDelay + 1)) + minDelay;

  setTimeout(playThunderSounds, delay);
}

/* Church */
// Play the bell sound iterations times
function playBellSound(iterations = 1) {
  if (!isPlaying) {
    return;
  }

  if (bellBuffer) {
    let bellSource = audioContext.createBufferSource();
    bellSource.buffer = bellBuffer;
    bellSource.connect(gainNode);
    bellSource.start(0);
  }

  if (iterations > 1) {
    setTimeout(() => playBellSound(iterations - 1), 3000);
  }
}

// Wait until the next o'clock, play the bell and wait for the following one
function playBellSoundEveryHour() {
  let now = new Date();
  let nextHour = new Date(now);
  nextHour.setHours(now.getHours() + 1, 0, 0, 0);

  // A bit later than o'clock, in case the timer fires slightly early
  setTimeout(() => {
    let date = new Date();

    // Browsers delay the timers of background tabs and of sleeping computers,
    // skip the bell if we are late
    if (date.getMinutes() === 0) {
      let hours = date.getHours();
      hours = hours % 12 ? hours % 12 : 12;
      playBellSound(hours);
    }

    playBellSoundEveryHour();
  }, nextHour - now + 100);
}

// Thunder sounds dictionary
let thunderSounds = {
  0: { file: "/media/sounds/thunder0.ogg", lightnings: 3, duration: 0.1 },
  1: { file: "/media/sounds/thunder1.ogg", lightnings: 1, duration: 0.2 },
  2: { file: "/media/sounds/thunder2.ogg", lightnings: 2, duration: 0.2 },
  3: { file: "/media/sounds/thunder3.ogg", lightnings: 2, duration: 0.1 },
  4: { file: "/media/sounds/thunder4.ogg", lightnings: 2, duration: 0.1 },
  5: { file: "/media/sounds/thunder5.ogg", lightnings: 1, duration: 0.3 },
  6: { file: "/media/sounds/thunder6.ogg", lightnings: 1, duration: 0.3 },
  7: { file: "/media/sounds/thunder7.ogg", lightnings: 4, duration: 0.1 },
  8: { file: "/media/sounds/thunder8.ogg", lightnings: 2, duration: 0.2 },
  9: { file: "/media/sounds/thunder9.ogg", lightnings: 2, duration: 0.2 },
  10: { file: "/media/sounds/thunder10.ogg", lightnings: 1, duration: 0.1 },
};
