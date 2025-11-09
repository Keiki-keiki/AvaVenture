using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

public class Clear : MonoBehaviour
{
    // Start is called before the first frame update
    public string nextSceneName = "Scenes/Start";
    void Start()
    {
        
    }

    // Update is called once per frame
    void Update()
    {
        if (Input.GetKey(KeyCode.Space))
        {
            LoadNextScenes();
        }
    }
    
    void LoadNextScenes()
    {
        SceneManager.LoadScene(nextSceneName);
    }
}
