using System;
using System.Collections;
using UnityEngine;
using UnityEngine.Networking;

namespace GenerativeGaming.Unity
{
    [Serializable]
    public class RenderParameters
    {
        public float fog_density = 0.02f;
        public int audio_lowpass_hz = 22000;
    }

    [Serializable]
    public class NarrativeBlueprintState
    {
        public string button;
        public string action;
        public int act = 1;
        public float tension = 0.10f;
        public string character;
        public float stability = 0.65f;
        public RenderParameters render_parameters = new RenderParameters();
    }

    /// <summary>
    /// Polls the local GenerativeGaming HTTP bridge (localhost:8001) and updates
    /// Unity 6 scene fog and audio low-pass filters in real time.
    /// </summary>
    public class GccNetworkBridge : MonoBehaviour
    {
        [Header("Bridge Endpoint")]
        [SerializeField] private string blueprintUrl = "http://127.0.0";
        [SerializeField] private float pollIntervalSeconds = 0.5f;

        [Header("Scene Targets")]
        [SerializeField] private AudioLowPassFilter ambientLowPassFilter;
        [SerializeField] private bool controlSceneFog = true;

        [Header("Live Telemetry (Read-Only)")]
        [SerializeField] private int currentAct = 1;
        [SerializeField] private float currentTension = 0.10f;
        [SerializeField] private float characterStability = 0.65f;

        private void Start()
        {
            StartCoroutine(PollBlueprintLoop());
        }

        private IEnumerator PollBlueprintLoop()
        {
            var wait = new WaitForSeconds(pollIntervalSeconds);
            while (enabled)
            {
                using (UnityWebRequest req = UnityWebRequest.Get(blueprintUrl))
                {
                    req.timeout = 2;
                    yield return req.SendWebRequest();

                    if (req.result == UnityWebRequest.Result.Success)
                    {
                        ApplyBlueprintJson(req.downloadHandler.text);
                    }
                }
                yield return wait;
            }
        }

        private void ApplyBlueprintJson(string json)
        {
            var state = JsonUtility.FromJson<NarrativeBlueprintState>(json);
            if (state == null) return;

            currentAct = state.act;
            currentTension = state.tension;
            characterStability = state.stability;

            if (state.render_parameters != null)
            {
                if (controlSceneFog)
                {
                    RenderSettings.fog = true;
                    RenderSettings.fogMode = FogMode.Exponential;
                    RenderSettings.fogDensity = state.render_parameters.fog_density;
                }

                if (ambientLowPassFilter != null)
                {
                    ambientLowPassFilter.cutoffFrequency = Mathf.Clamp(
                        state.render_parameters.audio_lowpass_hz,
                        500f,
                        22000f
                    );
                }
            }
        }
    }
}
