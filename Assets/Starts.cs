using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

public class Starts : MonoBehaviour
{
    public string nextSceneNameA = "Scenes/Level1";

    // Start is called before the first frame update
    void Start()
    {
        //Screen.SetResolution(1280, 720, false);
    }

    // Update is called once per frame
    void Update()
    {
        if (Input.GetKey(KeyCode.A))
        {
            LoadNextSceneA();
        }
    }

    void LoadNextSceneA()
    {
        SceneManager.LoadScene(nextSceneNameA);
    }
}
