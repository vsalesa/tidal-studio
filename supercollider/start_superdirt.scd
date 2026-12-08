// Arranca el servidor de audio y SuperDirt para Tidal Studio.
// Lo ejecuta automáticamente el servidor (sclang start_superdirt.scd).
(
// La ruta hay que guardarla ahora: dentro de waitForBoot ya no está disponible
~studioDir = PathName(thisProcess.nowExecutingPath).pathOnly;
if(\SuperDirt.asClass.isNil) {
    "ERROR: SuperDirt no está instalado. Ejecuta el instalador de Tidal Studio.".postln;
} {
    // Salida de audio elegida en Tidal Studio (vacío = la del sistema). La manda el servidor en TIDAL_SC_OUTDEVICE.
    ~studioOutDev = "TIDAL_SC_OUTDEVICE".getenv ? "";
    ~studioIsMac = thisProcess.platform.name == \osx;
    s.reboot {
        // Solo fijamos una salida si existe; si la has desenchufado, usamos la del sistema
        s.options.outDevice = if(~studioOutDev != "" and: { try { ServerOptions.outDevices.includesEqual(~studioOutDev) } { false } }) { ~studioOutDev } { nil };
        // En Mac no abrimos ninguna entrada de audio: si macOS cambia la entrada por defecto (un piano USB, unos
        // auriculares con micro…) a otra frecuencia de muestreo, el motor fallaba con «Mismatched sample rates».
        // Tidal Studio no graba del micrófono, así que no hace falta.
        s.options.inDevice = nil;
        s.options.numBuffers = 1024 * 256;
        s.options.memSize = 8192 * 32;
        s.options.numWireBufs = 2048;
        s.options.maxNodes = 1024 * 32;
        s.options.numOutputBusChannels = 2;
        s.options.numInputBusChannels = if(~studioIsMac) { 0 } { 2 };
        s.waitForBoot {
            ~dirt.free;
            ~dirt = SuperDirt(2, s);
            // SuperDirt solo lee wav/aif por defecto; Freesound baja .ogg y muchos packs traen .mp3/.flac
            ~dirt.fileExtensions = (~dirt.fileExtensions ++ #["ogg", "oga", "flac", "mp3"]).asSet.asArray;
            ~dirt.loadSoundFiles;
            // Tu biblioteca de Tidal Studio: cada carpeta de samples/ es un sonido
            ~studioSamples = "TIDAL_STUDIO_SAMPLES".getenv ?? { ~studioDir +/+ ".." +/+ "samples" };
            if(File.exists(~studioSamples)) { ~dirt.loadSoundFiles(~studioSamples +/+ "*") };
            // Pack opcional de cajas de ritmos (git clone en samples/packs/tidal-drum-machines)
            if(File.exists(~studioSamples +/+ "packs/tidal-drum-machines/machines")) {
                ~dirt.loadSoundFiles(~studioSamples +/+ "packs/tidal-drum-machines/machines/*/*")
            };
            s.sync;
            // Piano sin plugins, el resto de sintes "super…" y la trompeta (ver studio-synths.scd)
            (~studioDir +/+ "studio-synths.scd").load;
            // Biblioteca de sintetizadores propios (ts_rhodes, ts_pad, ts_acid…): ver studio-synthlib.scd
            (~studioDir +/+ "studio-synthlib.scd").load;
            s.sync;
            // N + 1 "orbits": una por pista d1..dN (Ajustes → Límites → Pistas, 12 por defecto; lo manda el servidor en
            // TIDAL_STUDIO_TRACKS) y la última (índice N) solo para el teclado MIDI, así tocar el piano no le
            // cambia la reverb ni el delay a dN. Cada orbit tiene sus efectos encendidos: más pistas, más CPU.
            ~studioTracks = ("TIDAL_STUDIO_TRACKS".getenv ? "12").asInteger.clip(12, 64);
            // Además, N orbits de EXPORTACIÓN (índices N+1 … 2N): su salida es un bus de audio privado, no la tarjeta de sonido.
            // El render aislado de «Exportar a WAV» toca solo en ellas y graba solo ese bus: lo que suene en directo no entra.
            ~studioExportBase = ~studioTracks + 1;
            ~studioExportBus = Bus.audio(s, 2);
            ~dirt.start(57120, (0 ! (~studioTracks + 1)) ++ (~studioExportBus.index ! ~studioTracks));
            // Grabadora del bus de exportación: escribe a disco desde un instante exacto (DiskOut)
            SynthDef(\ts_export_rec, { |bus = 0, buf = 0| DiskOut.ar(buf, In.ar(bus, 2)) }).add;
            s.sync;
            // Instrumentos de la biblioteca (una grabación por nota): ver studio-instruments.scd
            (~studioDir +/+ "studio-instruments.scd").load;
            // Motores de synth opcionales (Mi-UGens, VSTPlugin con Surge XT / Vital): ver studio-engines.scd
            (~studioDir +/+ "studio-engines.scd").load;
            // Teclado MIDI (piano USB…): suena al momento y la web lo traduce a Tidal. Ver studio-midi.scd
            try { (~studioDir +/+ "studio-midi.scd").load } { |e| ("MIDI no disponible: " ++ e.errorString).postln };
            // Lista de sonidos disponibles: la web marca en rojo los que falten en tu código
            ~studioListSounds = {
                var names = ~dirt.soundLibrary.buffers.keys ++ ~dirt.soundLibrary.synthEvents.keys ++ SynthDescLib.global.synthDescs.keys;
                ("TIDAL_STUDIO_SOUNDS: " ++ names.asArray.collect(_.asString).sort.join(" ")).postln;
            };
            ~studioListSounds.value;
            // Render aislado (ver server/exportrender.py). El archivo de notas tiene una por línea, separado por tabuladores:
            // segundos desde el ciclo 0, órbita (de exportación), ciclo, cps, delta y clave=tipo:valor (s texto, i entero, f/n decimal).
            // Se graba el bus privado desde T0 (marca de tiempo OSC exacta) y cada nota se manda a SuperDirt como /dirt/play
            // con la marca T0 + segundos: el mismo camino que Tidal, así que suena donde toca respecto a la grabación.
            ~studioExporting = false;
            ~studioExportRender = { |evPath, wavPath, dur|
                var lines, msgs, buf, syn, t0, late = 0, lead = 0.5, addr, now, tgt, err, n = 0;
                if(~studioExporting == true and: { Main.elapsedTime - ~studioExportAt < (~studioExportDur + 60) }) {
                    "TIDAL_STUDIO_EXPORT_ERROR:busy".postln;
                } {
                    ~studioExporting = true; ~studioExportAt = Main.elapsedTime; ~studioExportDur = dur;
                    try {
                        lines = File.readAllString(evPath).split($\n).select { |l| l.size > 0 };
                        msgs = lines.collect { |l|
                            var c = l.split($\t), m;
                            m = ["/dirt/play", "orbit", c[1].asInteger, "cps", c[3].asFloat, "cycle", c[2].asFloat, "delta", c[4].asFloat];
                            c.copyToEnd(5).do { |kv|
                                var i = kv.indexOf($=), k = kv.copyRange(0, i - 1), ty = kv[i + 1], raw = kv.copyToEnd(i + 3);
                                m = m ++ [k, switch(ty, $s, { raw }, $i, { raw.asInteger }, { raw.asFloat })];
                            };
                            [c[0].asFloat, m]
                        };
                    } { |e| err = e.errorString };
                    if(err.notNil) {
                        ~studioExporting = false;
                        ("TIDAL_STUDIO_EXPORT_ERROR:" ++ err.replace("\n", " ")).postln;
                    } {
                        buf = Buffer.alloc(s, 65536, 2);
                        s.sync;
                        buf.write(wavPath, "wav", "int24", 0, 0, true);
                        s.sync;
                        addr = NetAddr("127.0.0.1", NetAddr.langPort);
                        // la grabación empieza dentro de 1 s; el ciclo 0 es ese mismo instante
                        s.makeBundle(1.0, { syn = Synth.tail(RootNode(s), \ts_export_rec, [\bus, ~studioExportBus.index, \buf, buf.bufnum]) });
                        t0 = Main.elapsedTime + 1.0;
                        msgs.do { |pair|
                            tgt = t0 + pair[0];
                            now = Main.elapsedTime;
                            if(tgt - lead > now) { (tgt - lead - now).wait };
                            now = Main.elapsedTime;
                            if(tgt - now < 0.05) { late = late + 1 };
                            addr.sendBundle(tgt - now, pair[1]);
                            n = n + 1;
                        };
                        now = Main.elapsedTime;
                        s.makeBundle(max(0, t0 + dur - now), { syn.free });
                        (max(0, t0 + dur - now) + 0.6).wait;
                        buf.close;
                        s.sync;
                        buf.free;
                        ~studioExporting = false;
                        ("TIDAL_STUDIO_EXPORT_DONE:" ++ wavPath ++ "\t" ++ late.asString ++ "\t" ++ n.asString).postln;
                    };
                };
            };
            // Órdenes del servidor de Tidal Studio por OSC (solo desde este ordenador):
            // recargar un sonido recién instalado, quitarlo, grabar y volver a listar los sonidos.
            OSCdef(\tidalStudio, { |msg, time, addr|
                var cmd = msg[1].asString;
                if(addr.ip == "127.0.0.1") {
                    fork {
                        switch(cmd,
                            "reload", {
                                ~dirt.freeSoundFiles([msg[2].asSymbol]);
                                ~studioMultiForget.(msg[2]);
                                ~dirt.loadSoundFiles(msg[3].asString);
                                s.sync;
                                ("Sample recargado: " ++ msg[2]).postln;
                                ~studioListSounds.value;
                            },
                            "free", { ~dirt.freeSoundFiles([msg[2].asSymbol]); ~studioMultiForget.(msg[2]); ~studioListSounds.value },
                            "record", { s.record(msg[2].asString); ("Grabando en " ++ msg[2]).postln },
                            "stoprecord", { s.stopRecording; "Grabación terminada".postln },
                            "list", { ~studioListSounds.value },
                            // Render aislado para «Exportar a WAV»: msg[2] = archivo de notas, msg[3] = WAV, msg[4] = segundos
                            "exportrender", { ~studioExportRender.(msg[2].asString, msg[3].asString, msg[4].asString.asFloat) },
                            // Instrumentos VST (Surge XT, Vital…): ver studio-engines.scd
                            "vstadd", { ~studioVstAdd.(msg[2], msg[3].asString, msg[4].asString); 2.wait; ~studioListSounds.value },
                            "vsteditor", { ~studioVstEditor.(msg[2]) },
                            "vstsave", { ~studioVstSave.(msg[2], msg[3].asString) },
                            // Teclado MIDI: ver studio-midi.scd
                            "midiscan", { ~studioMidiScan.value },
                            "midiset", { ~studioMidiSet.(msg[2], msg[3]) },
                            "midinote", { ~studioMidiPlay.(msg[2].asString.asInteger, msg[3].asString.asInteger) },
                            "midicut", { ~studioMidiCut.value },
                            "midiout", { ~studioMidiOutSet.(msg[2] ? "") },
                            "midiprog", { ~studioMidiProg.(msg[2].asString.asInteger, msg[3].asString.asInteger) },
                            "midicc", { ~studioMidiCC.(msg[2].asString.asInteger, msg[3].asString.asInteger, msg[4].asString.asInteger) },
                            "midipanic", { ~studioMidiPanic.value },
                            "audioinfo", { ~studioAudioInfo.value }
                        );
                    };
                };
            }, '/tidalstudio');
            // Cada nota que suena se avisa a la web (pista, momento del ciclo, sonido) para iluminar
            // en el código el trozo que está sonando. Va al servidor de Tidal Studio por OSC (puerto 57140).
            ~dirt.receiveAction = { |to|
                { |e|
                    // Las notas del render de exportación (orbits ≥ ~studioExportBase) no iluminan el código en directo
                    if((e[\orbit] ? 0) < ~studioExportBase) { try {
                        to.sendMsg("/ts/ev", (e[\orbit] ? 0).asInteger, (e[\cycle] ? -1).asFloat, (e[\delta] ? 0).asFloat,
                            (e[\latency] ? 0).asFloat, (e[\s] ? "").asString, (e[\n] ? e[\note] ? 0).asFloat, (e[\cps] ? 0).asFloat);
                    } };
                }
            }.value(NetAddr("127.0.0.1", 57140));
            // Estado del audio para el servidor: qué salida usamos, a qué frecuencia y qué salidas hay.
            // Una línea por campo separada por tabuladores (los nombres de dispositivo pueden llevar espacios).
            ~studioOutDevices = { try { ServerOptions.outDevices.collect(_.asString) } { [] } };
            ~studioAudioInfo = {
                ("TIDAL_STUDIO_AUDIO:" ++ [s.options.outDevice ? "", s.sampleRate ? 0, s.options.numInputBusChannels].join("\t")).postln;
                ("TIDAL_STUDIO_AUDIO_DEVICES:" ++ ~studioOutDevices.value.join("\t")).postln;
            };
            ~studioAudioInfo.value;
            // Vigilante: si cambian las salidas de audio (enchufas o quitas algo) o el motor se cae, avisamos.
            // El servidor enseña «Reconectar audio» en la web.
            if(~studioAudioWatch.notNil) { ~studioAudioWatch.stop };
            ~studioAudioWatch = fork {
                var last = ~studioOutDevices.value, lost = false, now;
                loop {
                    3.wait;
                    now = ~studioOutDevices.value;
                    if(now != last) { ("TIDAL_STUDIO_AUDIO_DEVICES:" ++ now.join("\t")).postln; last = now };
                    if(s.serverRunning.not and: { lost.not }) { "TIDAL_STUDIO_AUDIO_LOST".postln; lost = true };
                    if(s.serverRunning and: { lost }) { lost = false };
                };
            };
            "SuperDirt listo para Tidal Studio".postln;
        };
        s.latency = 0.3;
    };
};
)
