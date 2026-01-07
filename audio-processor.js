class AudioProcessor extends AudioWorkletProcessor {
    constructor(options) {
        super();
        this.targetSampleRate = 16000;
        this.sourceSampleRate = options.processorOptions.sampleRate;
        this.buffer = [];
    }

    process(inputs, outputs, parameters) {
        const input = inputs[0];
        if (input.length > 0) {
            const inputData = input[0];

            // Simple downsampling (picking every Nth sample or averaging)
            // For better quality, a proper low-pass filter should be used, 
            // but for voice, simple decimation or linear interpolation is often enough.

            for (let i = 0; i < inputData.length; i++) {
                this.buffer.push(inputData[i]);
            }

            // When we have enough samples to produce a 16kHz output
            const ratio = this.sourceSampleRate / this.targetSampleRate;
            while (this.buffer.length >= ratio * 128) { // Process in chunks
                const outputLength = 128;
                const pcmData = new Int16Array(outputLength);

                for (let i = 0; i < outputLength; i++) {
                    const sourceIndex = Math.floor(i * ratio);
                    const sample = this.buffer[sourceIndex];
                    pcmData[i] = Math.max(-1, Math.min(1, sample)) * 0x7FFF;
                }

                this.port.postMessage(pcmData.buffer, [pcmData.buffer]);
                this.buffer = this.buffer.slice(Math.floor(outputLength * ratio));
            }
        }
        return true;
    }
}

registerProcessor('audio-processor', AudioProcessor);
